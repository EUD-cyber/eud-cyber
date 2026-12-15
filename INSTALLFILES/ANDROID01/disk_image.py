"""Build a fresh UEFI Android disk from a verified vendor ISO, never a host disk."""
import argparse
import hashlib
import gzip
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

RECIPE_VERSION = 1
KERNEL_OPTIONS = ('root=/dev/ram0 SRC=/android DATA=data HWACCEL=0 '
                  'console=tty0 console=ttyS0,115200 androidboot.console=ttyS0 '
                  'androidboot.enable_console=1')
DEPENDENCIES = ('qemu-img', 'sgdisk', 'losetup', 'mkfs.vfat', 'mkfs.ext4',
                'mount', 'umount', 'xorriso', 'grub-mkstandalone')


def command(args):
    result = subprocess.run([str(x) for x in args], check=True, capture_output=True,
                            text=True, timeout=1800)
    return result.stdout.strip()


def checksum(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for data in iter(lambda: stream.read(1024**2), b''):
            digest.update(data)
    return digest.hexdigest()


def grub_config():
    return ('set timeout=0\nset default=0\n'
            "menuentry 'CyberLab Android' {\n"
            '  search --no-floppy --label --set=root CYBERANDROID\n'
            f'  linux /android/kernel {KERNEL_OPTIONS}\n'
            '  initrd /android/initrd.img\n}\n')


def recipe(iso_sha256, size_gib):
    return dict(version=RECIPE_VERSION, iso_sha256=iso_sha256, size_gib=size_gib,
                kernel_options=KERNEL_OPTIONS,
                builder_sha256=checksum(Path(__file__)),
                guest_boot_sha256=checksum(Path(__file__).with_name('guest_boot.sh')))


def ethernet_config():
    """Android IpConfigStore v3: eth1 static, with no gateway or DNS entries."""
    output = bytearray(struct.pack('>i', 3))
    def utf(value):
        data = value.encode('ascii')
        output.extend(struct.pack('>H', len(data))+data)
    for value in ('ipAssignment', 'STATIC', 'linkAddress', '172.20.0.40'):
        utf(value)
    output.extend(struct.pack('>i', 24))
    for value in ('proxySettings', 'NONE', 'id', 'eth1', 'eos'):
        utf(value)
    return bytes(output)


INIT_HOOK = r'''
# CyberLab integration: bind an init fragment without modifying vendor images.
cp /android/system/etc/init/hw/init.rc /tmp/cyberlab-init.rc
cat >> /tmp/cyberlab-init.rc <<'CYBERLAB_INIT'

service cyberlab-bootstrap /system/bin/sh /data/local/cyberlab/boot.sh
    class late_start
    user root
    group root system shell inet net_admin
    seclabel u:r:su:s0
    disabled
    oneshot

on property:sys.boot_completed=1
    start cyberlab-bootstrap
CYBERLAB_INIT
mount --bind /tmp/cyberlab-init.rc /android/system/etc/init/hw/init.rc
# Require ADB authentication even during early boot, before bootstrap stops it.
sed 's/^ro.adb.secure=.*/ro.adb.secure=1/' /android/system/build.prop > /tmp/cyberlab-build.prop
mount --bind /tmp/cyberlab-build.prop /android/system/build.prop
'''


def patched_initrd(original):
    """Replace only the plaintext init entry; preserve every other CPIO entry."""
    blob = gzip.decompress(original)
    offset = 0
    replacements = []
    marker = b'exec ${SWITCH:-switch_root} /android /init'
    while offset+110 <= len(blob):
        if blob[offset:offset+6] != b'070701':
            offset += 1
            continue
        header = blob[offset:offset+110]
        size = int(header[54:62], 16)
        length = int(header[94:102], 16)
        start = (offset+110+length+3) & ~3
        end = (start+size+3) & ~3
        if not 0 < length < 4096 or end > len(blob):
            raise ValueError('Malformed vendor initramfs')
        name = blob[offset+110:offset+110+length-1]
        if name == b'init':
            data = blob[start:start+size]
            if data.count(marker) != 1:
                raise ValueError('Unsupported vendor init handoff; refusing to guess')
            data = data.replace(marker, INIT_HOOK.encode('utf-8')+b'\n'+marker)
            updated = header[:54]+f'{len(data):08x}'.encode()+header[62:]
            entry = updated+blob[offset+110:start]+data
            entry += b'\0' * (-len(entry) % 4)
            replacements.append((offset, end, entry))
        offset = end
    if len(replacements) != 1:
        raise ValueError('Expected exactly one vendor init entry')
    start, end, data = replacements[0]
    return gzip.compress(blob[:start]+data+blob[end:], mtime=0)


def build(iso, destination, iso_sha256, size_gib=32):
    """Only use freshly created regular image files and their own loop devices."""
    iso, destination = Path(iso).resolve(), Path(destination).resolve()
    if type(size_gib) is not int or not 16 <= size_gib <= 1024:
        raise ValueError('Android disk must be an integer size of 16..1024 GiB')
    if not iso.is_file() or checksum(iso) != iso_sha256:
        raise ValueError('Vendor ISO checksum mismatch')
    missing = [name for name in DEPENDENCIES if not shutil.which(name)]
    if missing:
        raise ValueError('Missing disk builder tools: ' + ', '.join(missing))
    if not hasattr(os, 'geteuid') or os.geteuid() != 0:
        raise ValueError('Build Android disks as root on the Linux/Proxmox host')
    manifest = destination.with_suffix(destination.suffix + '.json')
    plan = recipe(iso_sha256, size_gib)
    if destination.exists() or manifest.exists():
        if not destination.is_file() or not manifest.is_file():
            raise ValueError('Incomplete existing Android image cache; inspect it first')
        recorded = json.loads(manifest.read_text(encoding='utf-8'))
        if recorded.get('recipe') != plan or recorded.get('sha256') != checksum(destination):
            raise ValueError('Existing Android disk cache does not match this recipe/checksum')
        print('Reusing verified Android UEFI disk image.', flush=True)
        return destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='cyberlab-android-build-') as temporary:
        work = Path(temporary)
        raw, finished = work/'android.raw', work/'android.qcow2'
        root, esp = work/'root', work/'esp'
        root.mkdir(); esp.mkdir()
        # Exclusive regular file creation prevents passing a physical block device.
        with raw.open('xb') as stream:
            stream.truncate(size_gib * 1024**3)
        print('Android disk: partitioning a new temporary image...', flush=True)
        command(['sgdisk', '--clear', '--new=1:2048:+256M', '--typecode=1:ef00',
                 '--new=2:0:0', '--typecode=2:8300', raw])
        loop = command(['losetup', '--find', '--show', '--partscan', raw])
        mounted = []
        try:
            # Confirm ownership before any partition format command.
            backing = command(['losetup', '--noheadings', '--output', 'BACK-FILE', loop])
            if Path(backing).resolve() != raw:
                raise ValueError('Loop device ownership mismatch; refusing to format')
            command(['mkfs.vfat', '-F', '32', '-n', 'ANDROIDESP', loop+'p1'])
            command(['mkfs.ext4', '-q', '-F', '-L', 'CYBERANDROID',
                     '-O', '^metadata_csum,^64bit', loop+'p2'])
            for device, target in ((loop+'p2', root), (loop+'p1', esp)):
                command(['mount', device, target]); mounted.append(target)
            print('Android disk: copying vendor system and boot files...', flush=True)
            # Preserve the exact vendor ISO files. No vendor binaries are in Git.
            android = root/'android'
            command(['xorriso', '-osirrox', 'on', '-indev', iso, '-extract', '/', android])
            if not all((android/name).is_file() for name in ('kernel', 'initrd.img', 'system.efs')):
                raise ValueError('Unsupported vendor ISO layout; expected kernel/initrd.img/system.efs')
            (android/'data').mkdir(exist_ok=True)
            seed = android/'data'
            guest = seed/'local/cyberlab'
            guest.mkdir(parents=True)
            shutil.copyfile(Path(__file__).with_name('guest_boot.sh'), guest/'boot.sh')
            os.chmod(guest/'boot.sh', 0o700)
            ethernet = seed/'misc/ethernet'
            ethernet.mkdir(parents=True)
            (ethernet/'ipconfig.txt').write_bytes(ethernet_config())
            os.chown(ethernet, 1000, 1000)
            os.chown(ethernet/'ipconfig.txt', 1000, 1000)
            os.chmod(ethernet/'ipconfig.txt', 0o600)
            initrd = android/'initrd.img'
            initrd.write_bytes(patched_initrd(initrd.read_bytes()))
            (root/'cyberlab-image.json').write_text(json.dumps(plan, indent=2)+'\n', encoding='utf-8')
            boot = esp/'EFI/BOOT'
            boot.mkdir(parents=True)
            cfg = work/'grub.cfg'
            cfg.write_text(grub_config(), encoding='utf-8')
            print('Android disk: installing UEFI fallback bootloader with HWACCEL=0...', flush=True)
            command(['grub-mkstandalone', '--format=x86_64-efi',
                     '--modules=part_gpt fat ext2 normal linux search search_label',
                     '--output='+str(boot/'BOOTX64.EFI'), 'boot/grub/grub.cfg='+str(cfg)])
            command(['sync'])
        finally:
            for target in reversed(mounted):
                command(['umount', target])
            command(['losetup', '--detach', loop])
        print('Android disk: creating the reusable QCOW2 template...', flush=True)
        command(['qemu-img', 'convert', '-f', 'raw', '-O', 'qcow2', raw, finished])
        info = json.loads(command(['qemu-img', 'info', '--output=json', finished]))
        if info.get('format') != 'qcow2' or info.get('backing-filename') or info.get('virtual-size') != size_gib*1024**3:
            raise ValueError('Invalid generated Android disk image')
        result = dict(recipe=plan, sha256=checksum(finished))
        # Cache publication happens only after a complete, unmounted image exists.
        staged = destination.with_suffix(destination.suffix+'.building')
        if staged.exists():
            raise ValueError('An Android disk build is already staged; inspect it first')
        with staged.open('xb') as output, finished.open('rb') as source:
            shutil.copyfileobj(source, output, length=1024**2)
        os.chmod(staged, 0o600)
        staged.replace(destination)
        manifest.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
        os.chmod(manifest, 0o600)
    print('Android UEFI disk image prepared and verified.', flush=True)
    return destination


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--iso', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--iso-sha256', required=True)
    parser.add_argument('--size-gib', type=int, default=32)
    args = parser.parse_args()
    try:
        build(args.iso, args.output, args.iso_sha256, args.size_gib)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f'Android disk build stopped: {error}\n')

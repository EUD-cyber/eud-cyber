"""Create one LAN4 Android evaluation VM, retaining it for console installation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import urllib.request
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from MOBILE.network import android_mac
from installer_menu import android_hardware

ISO_NAME = 'Bliss-v16.9.7-x86_64-OFFICIAL-foss-20241011.iso'
ISO_URL = 'https://downloads.sourceforge.net/project/blissos-x86/Official/BlissOS16/FOSS/Generic/' + ISO_NAME
ISO_SHA256 = '735cb962ec6bd92b62eb82a812831a38d79a0dfdf12b7973d2d0f7ab001ba68e'


def command(args, run=subprocess.run):
    return run(args, check=True, capture_output=True, text=True, timeout=60).stdout.strip()


def image_settings(env):
    url, digest = env.get('ANDROID01_ISO_URL'), env.get('ANDROID01_ISO_SHA256')
    if bool(url) != bool(digest):
        raise ValueError('Set ANDROID01_ISO_URL and ANDROID01_ISO_SHA256 together')
    url, digest = url or ISO_URL, digest or ISO_SHA256
    parsed = urlparse(url)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError('ISO URL must be HTTP(S), without credentials')
    if not re.fullmatch('[a-fA-F0-9]{64}', digest):
        raise ValueError('ISO SHA256 must contain exactly 64 hexadecimal characters')
    return url, digest.lower()


def sha256(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(chunk)
    return result.hexdigest()


def cache_iso(path, url, digest, *, opener=urllib.request.urlopen):
    path = Path(path)
    if path.exists():
        if not path.is_file() or sha256(path) != digest:
            raise ValueError(f'ISO cache checksum mismatch: {path}; inspect/remove this file and retry')
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.android-', suffix='.part', dir=path.parent)
    try:
        size = 0
        with os.fdopen(fd, 'wb') as stream, opener(url, timeout=60) as response:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > 8 * 1024**3:
                    raise ValueError('ISO exceeds the 8 GiB download limit')
                stream.write(chunk)
        if not size or sha256(Path(temporary)) != digest:
            raise ValueError('Downloaded ISO failed SHA256 verification; no VM created')
        os.chmod(temporary, 0o644)
        # Do not overwrite another process's cache entry.
        if path.exists():
            if sha256(path) != digest:
                raise ValueError('ISO cache changed during download')
        else:
            os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def inventory(run):
    data = json.loads(command(['pvesh', 'get', '/cluster/resources', '--type', 'vm', '--output-format', 'json'], run))
    if not isinstance(data, list) or any(not isinstance(row, dict) for row in data):
        raise ValueError('Invalid cluster VM inventory')
    return data


def check_network(lab, bridge, mode, run):
    """Require the local firewall's sixth NIC; never rebuild an existing gateway."""
    command(['ovs-vsctl', 'br-exists', bridge], run)
    gateways = [row for row in inventory(run) if row.get('name') == f'lab{lab}-opnsense']
    if len(gateways) != 1:
        raise ValueError('Create the new Single OPNsense with LAN4 first; existing gateways are not upgraded')
    if gateways[0].get('status') != 'running':
        raise ValueError('Start the LAN4 OPNsense VM before creating Android')
    expected = f'lab{lab}_lan4'
    if mode == 'sonic':
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'SONIC'))
        from big_network import endpoint_bridges
        expected = endpoint_bridges(lab, 'OPNSENSE', mobile=True)['LAN4_BRIDGE']
    config = command(['qm', 'config', str(gateways[0]['vmid'])], run)
    nets = dict(re.findall(r'^(net\d+): (.+)$', config, re.M))
    if 'net4' not in nets or f'bridge={expected}' not in nets.get('net5', '').split(','):
        raise ValueError('OPNsense lacks the LAN4 net5 cable. Create a fresh Single OPNsense; no VM created')
    if mode != 'sonic' and bridge != expected:
        raise ValueError('Unexpected LAN4 bridge')
    if mode == 'sonic' and bridge != endpoint_bridges(lab, 'ANDROID01')['BRIDGE']:
        raise ValueError('Unexpected Android SONiC cable')


def check_mac(mac, configs=Path('/etc/pve/qemu-server')):
    for path in configs.glob('*.conf'):
        if re.search(r'^net\d+: .*' + re.escape(mac), path.read_text(encoding='utf-8'), re.M | re.I):
            raise ValueError(f'Android MAC is already attached in {path.name}, including snapshots')


def create(lab, env, *, run=subprocess.run, download=cache_iso):
    mac = android_mac(lab)
    hardware = android_hardware(env)
    url, digest = image_settings(env)
    disk_storage, iso_storage = env.get('LVM', 'local-lvm'), env.get('LOCAL', 'local')
    if any(not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]*', value) for value in (disk_storage, iso_storage)):
        raise ValueError('Invalid Proxmox storage name')
    bridge = env.get('ANDROID01_BRIDGE', f'lab{lab}_lan4')
    mode = env.get('CYBERLAB_NETWORK_MODE', 'ovs')
    if mode not in ('ovs', 'sonic'):
        raise ValueError('Unknown lab topology')
    if not re.fullmatch(r'(?:lab[1-9][0-9]?_lan4|(?:SW_LAN1|L[1-9][0-9]?_SW1)_Eth56)', bridge):
        raise ValueError('Invalid Android LAN4 bridge')
    # pvesm validates both storage content support and active state.
    storages = command(['pvesm', 'status', '--content', 'iso', '--enabled', '1'], run)
    if not any(row.split()[:1] == [iso_storage] and 'active' in row.split() for row in storages.splitlines()[1:]):
        raise ValueError('LOCAL must be an active ISO-capable storage')
    filename = f'cyberlab-android-{digest}.iso'
    volume = f'{iso_storage}:iso/{filename}'
    iso_path = Path(command(['pvesm', 'path', volume], run))
    if not iso_path.is_absolute() or iso_path.name != filename:
        raise ValueError('Unexpected ISO storage path')
    check_network(lab, bridge, mode, run)
    check_mac(mac)
    name = f'lab{lab}-android01'
    before = inventory(run)
    if any(str(g.get('name', '')).lower().startswith(name) for g in before):
        raise ValueError('Android01 already exists; no duplicate created')
    print('Downloading/checking the Android ISO (approximately 2 GiB)...', flush=True)
    download(iso_path, url, digest)
    # Revalidate after the long download, before the first VM write.
    check_network(lab, bridge, mode, run)
    check_mac(mac)
    guests = inventory(run)
    if any(str(g.get('name', '')).lower().startswith(name) for g in guests):
        raise ValueError('Android01 was created during download; stopping')
    used = {int(g['vmid']) for g in guests}
    vmid = next((value for value in range(lab * 1000, lab * 1000 + 900) if value not in used), None)
    if vmid is None:
        raise ValueError('No free VMID in the selected lab range')
    description = 'Mobile sprint 1: ISO attached; Android OS/network acceptance pending. See INSTALLFILES/ANDROID01/README.md.'
    args = ['qm', 'create', str(vmid), '--name', name, '--description', description,
            '--machine', 'q35', '--bios', 'ovmf', '--efidisk0', f'{disk_storage}:0,efitype=4m,pre-enrolled-keys=0',
            '--cpu', 'host', '--cores', str(hardware['cpu']), '--memory', str(hardware['memory_mib']),
            '--balloon', '0', '--ostype', 'l26', '--scsihw', 'virtio-scsi-pci',
            '--scsi0', f'{disk_storage}:{int(hardware["disk_gib"])}',
            '--ide2', volume + ',media=cdrom', '--boot', 'order=ide2;scsi0',
            '--vga', 'std', '--tablet', '1', '--net0', f'virtio={mac},bridge={bridge}']
    # Failed VMs are retained; there is deliberately no qm destroy or overwrite.
    try:
        command(args, run)
        command(['qm', 'start', str(vmid)], run)
    except subprocess.SubprocessError as exc:
        raise RuntimeError(f'Android VM {vmid} may be partially created and is retained for inspection') from exc
    print(f'VM {vmid} started from ISO. Open Proxmox Console; boot/installation and DHCP are NOT yet verified.', flush=True)
    return vmid


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lab', type=int, required=True)
    args = parser.parse_args()
    try:
        if os.geteuid() != 0:
            raise ValueError('Run from the root Proxmox installer')
        import fcntl
        with open('/run/lock/cyberlab-android-install.lock', 'a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            create(args.lab, os.environ)
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
        parser.exit(1, f'Android installation stopped: {exc}\n')

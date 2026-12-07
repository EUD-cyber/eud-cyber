#!/usr/bin/env python3
"""Install the pinned SONiC VS build as a clean LAN1 switch on Proxmox."""
import argparse
import gzip
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

from serial_bootstrap import provision
from progress import Progress, copy_stream
from guest_config import switch_settings, load_plan, parse_components
from big_network import identity

ROOT = Path(__file__).resolve().parent
BUILD = 1293322
REVISION = '5febf156d1251b717ffe5add13f9fd37ed045151'
CACHE = Path('/var/lib/cyberlab-switches/images')
STATE = Path('/var/lib/cyberlab-switches')


def allocate_vmid(guests, lab=1):
    used = {int(guest['vmid']) for guest in guests}
    candidate = next((vmid for vmid in range(lab * 1000 + 901, (lab + 1) * 1000) if vmid not in used), None)
    if candidate is None:
        raise ValueError(f'No free switch VMID in {lab * 1000 + 901}..{(lab + 1) * 1000 - 1}')
    return candidate


def command(*args):
    return subprocess.run([str(x) for x in args], check=True, capture_output=True, text=True, timeout=600).stdout


def azure_url(fetch=None):
    def get_json(url):
        with urllib.request.urlopen(url, timeout=45) as response:
            return json.load(response)
    fetch = fetch or get_json
    base = f'https://dev.azure.com/mssonic/build/_apis/build/builds/{BUILD}'
    build = fetch(base + '?api-version=7.1')
    if (build.get('result') != 'succeeded' or build.get('sourceBranch') != 'refs/heads/202605'
            or build.get('sourceVersion') != REVISION or build.get('definition', {}).get('name') != 'Azure.sonic-buildimage.official.vs'):
        raise ValueError('Azure build identity mismatch')
    artifacts = fetch(base + '/artifacts?api-version=7.1')
    resource = next(a['resource'] for a in artifacts['value'] if a['name'] == 'sonic-buildimage.vs')
    url = resource['downloadUrl']
    if not url.startswith('https://') or 'format=zip' not in url:
        raise ValueError('Unexpected Azure artifact URL')
    # Same redirect used by Azure/sonic-build-web/routes/api.js; no whole-artifact ZIP.
    return url.replace('format=zip', 'format=file') + '&subPath=%2Ftarget%2Fsonic-vs.img.gz'


def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as source, Progress('Checking image SHA-256', path.stat().st_size) as progress:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            value.update(chunk)
            progress.advance(len(chunk))
    return value.hexdigest()


def download_image(resolve, destination, attempts=5):
    """Retry transport failures; append only a validated range of the same object."""
    destination.unlink(missing_ok=True)
    validator = None
    total = None
    for attempt in range(1, attempts + 1):
        offset = destination.stat().st_size if destination.exists() and validator else 0
        try:
            with Progress('Resolving image download', activity=True):
                url = resolve()
            headers = {'Accept-Encoding': 'identity'}
            if offset:
                headers.update({'Range': f'bytes={offset}-', 'If-Range': validator})
            with Progress('Connecting to image server', activity=True):
                response = urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=180)
            with response:
                status = response.status
                length = response.headers.get('Content-Length', '')
                remaining = int(length) if length.isdigit() else None
                etag = response.headers.get('ETag', '')
                if status == 206:
                    match = re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)', response.headers.get('Content-Range', ''))
                    if (not offset or not match or int(match[1]) != offset
                            or int(match[2]) != int(match[3]) - 1
                            or (total is not None and int(match[3]) != total)
                            or (etag and etag != validator)):
                        raise ValueError('Image server returned an invalid resume range or changed object')
                    total = int(match[3])
                    if remaining is not None and remaining != total - offset:
                        raise ValueError('Image server returned inconsistent range length')
                    remaining = total - offset
                elif status == 200:
                    # A server ignoring Range or a changed If-Range object requires a fresh file.
                    offset = 0
                    total = remaining
                    validator = etag if etag and not etag.startswith('W/') else None
                else:
                    raise ValueError(f'Unexpected image HTTP status {status}')
                label = f'Download remaining (resumed at {offset / 1024**2:.1f} MiB)' if offset else 'Download'
                with destination.open('ab' if offset else 'wb') as output:
                    copy_stream(response, output, label, remaining)
            return
        except (OSError, http.client.HTTPException) as error:
            if isinstance(error, urllib.error.HTTPError) and error.code not in (408, 429, 500, 502, 503, 504):
                raise
            if attempt == attempts:
                raise
            delay = min(5 * 2**(attempt - 1), 30)
            reason = f'HTTP {error.code}' if isinstance(error, urllib.error.HTTPError) else type(error).__name__
            print(f'Image download interrupted ({reason}); retry {attempt + 1}/{attempts} in {delay}s. '
                  + ('Will attempt to resume verified partial data.' if validator else 'Server has no strong ETag; restarting transfer.'), flush=True)
            time.sleep(delay)


def image():
    CACHE.mkdir(parents=True, exist_ok=True, mode=0o700)
    target = CACHE / f'sonic-vs-{BUILD}.img'
    receipt = target.with_suffix('.json')
    source = os.environ.get('SONIC_IMAGE', '')
    expected = os.environ.get('SONIC_IMAGE_SHA256', '').lower()
    if expected and not re.fullmatch('[0-9a-f]{64}', expected):
        raise ValueError('Invalid SONIC_IMAGE_SHA256 (checksum of the input file)')
    if target.exists() and receipt.exists() and not source:
        if digest(target) != json.loads(receipt.read_text())['sha256']:
            raise ValueError('Cached SONiC image checksum mismatch; inspect the cache')
        print('Using verified cached SONiC image.', flush=True)
        return target
    download = target.with_suffix('.download.part')
    expanded = target.with_suffix('.img.part')
    try:
        if source and not source.startswith('https://'):
            local = Path(source)
            if not local.is_file():
                raise ValueError('SONIC_IMAGE must be an existing image file or HTTPS URL')
            with local.open('rb') as src, download.open('wb') as dst:
                copy_stream(src, dst, 'Copying local image', local.stat().st_size)
        else:
            print(f'Downloading SONiC VS build {BUILD} from Azure / configured HTTPS source...', flush=True)
            download_image(lambda: source or azure_url(), download)
        if expected and digest(download) != expected:
            raise ValueError('Downloaded/input image checksum mismatch')
        with download.open('rb') as f:
            compressed = f.read(2) == b'\x1f\x8b'
        if compressed:
            with gzip.open(download, 'rb') as src, expanded.open('wb') as dst:
                # Gzip's original-size field wraps at 4 GiB; do not invent a total.
                copy_stream(src, dst, 'Decompressing image')
        else:
            download.replace(expanded)
        info = json.loads(command('qemu-img', 'info', '--output=json', expanded))
        if info.get('format') not in ('raw', 'qcow2') or info.get('virtual-size', 0) < 1024**3 or info.get('backing-filename'):
            raise ValueError('Not a standalone SONiC VM disk image')
        expanded.replace(target)
        receipt.write_text(json.dumps({'build': BUILD, 'revision': REVISION, 'sha256': digest(target)}, indent=2) + '\n')
        return target
    finally:
        download.unlink(missing_ok=True)
        expanded.unlink(missing_ok=True)


def preflight(args):
    settings = identity(args.lab, getattr(args, 'lan', 1), getattr(args, 'management_ip', None))
    if getattr(args, 'lan', 1) == 1 and settings['address'] != '172.20.0.201':
        raise ValueError('The default switch uses 172.20.0.201; choose a new switch for a custom management IP')
    if getattr(args, 'lan', 1) != 1:
        reserved = {'172.20.0.201'}
        for profile in ROOT.parent.glob('*/connections.json'):
            address = json.loads(profile.read_text(encoding='utf-8')).get('host')
            if address: reserved.add(address)
        if settings['address'] in reserved:
            raise ValueError('Management IP is reserved for a standard VM/switch')
    if args.cores != 4 or not 2048 <= args.memory <= 131072 or not re.fullmatch(r'[1-9][0-9]*G', args.disk):
        raise ValueError('Invalid SONiC hardware settings')
    if int(args.disk[:-1]) < 16:
        raise ValueError('SONiC disk must be at least 16G (total size)')
    if args.ports != 20:
        raise ValueError('This topology requires exactly 20 SONiC data ports')
    storage = os.environ.get('LVM', 'local-lvm')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', storage):
        raise ValueError('Invalid disk storage')
    guests = json.loads(command('pvesh', 'get', '/cluster/resources', '--type', 'vm', '--output-format', 'json'))
    for file in STATE.glob('*.json'):
        state = json.loads(file.read_text())
        owner = state.get('switch_vmid', 0)
        same_lab = state.get('lab', owner // 1000 if type(owner) is int else None) == args.lab
        if state.get('name') != settings['name'] and state.get('management_address') == settings['address'] and same_lab:
            raise ValueError('Management IP is already reserved by another switch')
    name = settings['vm_name']
    if any(str(g.get('name', '')).lower() == name or str(g.get('name', '')).lower().startswith(name + '-') for g in guests):
        raise ValueError(f'{name} already exists; no VM changed')
    command('ovs-vsctl', 'br-exists', settings['management_bridge'])
    args.vmid = allocate_vmid(guests, args.lab)
    state_file = STATE / (settings['name'] + '.json')
    if state_file.exists():
        state = json.loads(state_file.read_text())
        if state.get('port_naming') != 'sonic' or state.get('legacy_port_naming') or state.get('ports', 0) > args.ports:
            raise ValueError('Existing cables need migration/review before a fresh switch installation')
        owned_id = state.get('switch_vmid')
        if type(owned_id) is not int or not args.lab * 1000 + 901 <= owned_id < (args.lab + 1) * 1000 or state.get('name') != settings['name']:
            raise ValueError('Invalid cable ownership state')
        if owned_id in {int(guest['vmid']) for guest in guests}:
            raise ValueError(f'Existing cables belong to occupied VMID {owned_id}; review before installing')
        args.vmid = owned_id
    if Path('/etc/network/interfaces.new').exists():
        raise ValueError('Apply/revert pending Proxmox network changes first')
    status = command('pvesm', 'status', '--storage', storage, '--content', 'images')
    if not any(len(fields) >= 3 and fields[0] == storage and fields[2] == 'active'
               for line in status.splitlines() if (fields := line.split())):
        raise ValueError('Selected disk storage is not active')
    return storage


def select_new_switch(args):
    """Extra switches get independent names/cables; never reuse an existing role."""
    settings = switch_settings(2, args.management_ip)
    if settings['address'] == '172.20.0.201':
        raise ValueError('172.20.0.201 is reserved for the default switch')
    guests = json.loads(command('pvesh','get','/cluster/resources','--type','vm','--output-format','json'))
    for number in range(2, 100):
        candidate = identity(args.lab, number, settings['address'])
        if (STATE / (candidate['name']+'.json')).exists(): continue
        if any(str(g.get('name','')).lower().startswith(candidate['vm_name']) for g in guests): continue
        args.lan = number
        return
    raise ValueError('No free additional switch identity (2..99)')


def save_topology(args, settings, ready):
    file = STATE / (settings['name']+'.json')
    data = json.loads(file.read_text())
    if data.get('switch_vmid') != args.vmid:
        raise ValueError('Switch ownership changed during installation')
    data.update(topology='single-20-v1', lab=args.lab, management_address=settings['address'],
                port_plan=load_plan(), ready=ready)
    from switch_ports import atomic_write
    atomic_write(file, json.dumps(data, indent=2)+'\n')


def install(args):
    lan = getattr(args, 'lan', 1)
    components=getattr(args,'components',None)
    parse_components(components)  # Reject invalid selections before creating a VM.
    settings = identity(args.lab, lan, getattr(args, 'management_ip', None))
    print('[1/6] Checking Proxmox host, VMID and storage...', flush=True)
    storage = preflight(args)
    print('[2/6] Preparing SONiC image...', flush=True)
    disk = image()  # A failed download never leaves an empty VM behind.
    info = json.loads(command('qemu-img', 'info', '--output=json', disk))
    if info['virtual-size'] > int(args.disk[:-1]) * 1024**3:
        raise ValueError('Selected disk is smaller than the image; increase SONIC_HDD')
    # Recheck cluster/host after the potentially long download.
    preflight(args)
    vmid = args.vmid
    print(f'[3/6] Creating VM {vmid} / {settings["vm_name"]} and importing disk...' , flush=True)
    command('qm', 'create', vmid, '--name', settings['vm_name'], '--cores', args.cores,
            '--memory', args.memory, '--balloon', 0, '--cpu', 'host', '--ostype', 'l26',
            '--bios', 'seabios', '--machine', 'pc', '--serial0', 'socket', '--vga', 'serial0',
            '--net0', f'e1000e,bridge={settings["management_bridge"]},firewall=0' , '--onboot', 0)
    with Progress('Importing disk into Proxmox storage', activity=True):
        command('qm', 'disk', 'import', vmid, disk, storage)
    from switch_ports import parse_config
    config = parse_config(command('qm', 'config', vmid))
    volume = config.get('unused0', '').split(',')[0]
    if not volume.startswith(storage + ':'):
        raise ValueError('Cannot identify the newly imported SONiC disk; VM retained for inspection')
    command('qm', 'set', vmid, '--virtio0', volume, '--boot', 'order=virtio0')
    if info['virtual-size'] < int(args.disk[:-1]) * 1024**3:
        command('qm', 'disk', 'resize', vmid, 'virtio0', args.disk)
    print('[4/6] Creating OVS cables and attaching switch data NICs...', flush=True)
    subprocess.run([sys.executable, str(ROOT / 'switch_ports.py'), '--switch-vmid', str(vmid),
                    '--name', settings['name'], '--ports', str(args.ports),
                    '--source-bridge', settings['source_bridge'], '--management-bridge', settings['management_bridge'], '--apply'], check=True)
    save_topology(args, settings, False)
    if lan == 1:
        # A separate 21st NIC is reserved for capture; the 20 data cables and
        # their fixed VLAN/endpoint assignments remain unchanged.
        subprocess.run([sys.executable, str(ROOT.parent / 'CAPTURE/host.py'),
                        'prepare-switch', '--lab', str(args.lab), '--vmid', str(vmid)], check=True)
    command('qm', 'start', vmid)
    print('[5/6] First boot and serial configuration (up to 40 minutes); close other serial/GUI consoles...', flush=True)
    with Progress('SONiC boot / configuration', activity=True):
        if components:
            provision(vmid,lan,settings['address'],components=components)
        elif lan == 1 and not getattr(args, 'management_ip', None):
            provision(vmid)
        else:
            provision(vmid, lan, settings['address'])
    print('[6/6] Preparing switch capture control and automatic VM startup...', flush=True)
    if lan == 1:
        # Switch-owned setup completes before readiness is published. This runs
        # without GuacVM and never starts source mirroring.
        subprocess.run([sys.executable, str(ROOT.parent / 'CAPTURE/host.py'),
                        'install-control', '--lab', str(args.lab)], check=True)
    command('qm', 'set', vmid, '--onboot', 1)
    save_topology(args, settings, True)
    print(f'SONiC ready: VM {vmid}; admin@{settings["address"]}:22. 20 access ports, VLAN 100/200/300; no data IP. No endpoint VMs moved.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lab', type=int, default=1)
    parser.add_argument('--lan', type=int, default=1)
    parser.add_argument('--new-switch', action='store_true', default=os.environ.get('SONIC_NEW_SWITCH') == '1')
    parser.add_argument('--management-ip', default=os.environ.get('SONIC_MANAGEMENT_IP') or None)
    parser.add_argument('--components',help='Explicit full-install selection for initial port descriptions')
    parser.add_argument('--cores', type=int, choices=(4,), default=4)
    parser.add_argument('--memory', type=int, default=4096)
    parser.add_argument('--disk', default='16G')
    parser.add_argument('--ports', type=int, default=int(os.environ.get('SONIC_PORTS', '20')))
    args = parser.parse_args()
    if not hasattr(os, 'geteuid') or os.geteuid() != 0:
        parser.error('Run through install.sh as root on Proxmox')
    try:
        import fcntl
        with open('/run/lock/cyberlab-sonic-install.lock', 'a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if args.new_switch: select_new_switch(args)
            install(args)
    except (ValueError, RuntimeError, OSError, http.client.HTTPException, StopIteration, KeyError, subprocess.SubprocessError) as exc:
        print(f'SONiC installation stopped: {exc}. Any created VM is retained for inspection.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())

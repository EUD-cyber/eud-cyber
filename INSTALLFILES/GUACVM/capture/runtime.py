#!/usr/bin/env python3
"""GuacVM capture isolation. Called locally by systemd, never from browser input."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path('/opt/cyberlab-capture')
CONFIG = Path('/etc/cyberlab-capture.json')
CONTAINER = 'cyberlab-capture-wireshark'
NETWORK = 'cyberlab-capture-gui'
OWNER = 'net05-v1'
LOCK = Path('/run/lock/cyberlab-capture.lock')
RESTART_UNIT = 'cyberlab-capture-viewer-restart.service'


def restart_service():
    return '''[Unit]
Description=Restart only the owned CyberLab Wireshark viewer and restore mirror0
After=docker.service
Requires=docker.service
ConditionPathExists=/etc/cyberlab-capture.json
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /opt/cyberlab-capture/runtime.py restart-viewer
TimeoutStartSec=30
'''


def run(*args, check=True):
    return subprocess.run([str(x) for x in args], check=check, text=True,
                          capture_output=True, timeout=120)


def read_json(*args):
    return json.loads(run(*args).stdout)


def pull_image():
    """Retry temporary registry failures within the existing 30-minute budget."""
    command = ['docker', 'compose', '-f', str(ROOT/'compose.json'), 'pull']
    deadline = time.monotonic() + 1800
    transient = ('retry-after', 'toomanyrequests', 'too many requests',
                 '429 too many requests', 'status code 429', 'status: 429',
                 '502 bad gateway', '503 service unavailable',
                 '504 gateway timeout', 'connection reset', 'unexpected eof',
                 'i/o timeout', 'tls handshake timeout', 'temporary failure',
                 'connection timed out', 'context deadline exceeded')
    for attempt in range(1, 6):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('Wireshark image download exceeded 30 minutes')
        print(f'Pulling pinned Wireshark image (attempt {attempt}/5)...', flush=True)
        result = subprocess.run(command, text=True, capture_output=True, timeout=remaining)
        if result.stdout:
            print(result.stdout, end='' if result.stdout.endswith('\n') else '\n', flush=True)
        if result.stderr:
            print(result.stderr, end='' if result.stderr.endswith('\n') else '\n', file=sys.stderr, flush=True)
        if result.returncode == 0:
            return
        detail = ((result.stdout or '') + (result.stderr or '')).lower()
        delay = 5 * 2 ** (attempt - 1)
        if attempt == 5 or not any(marker in detail for marker in transient):
            raise subprocess.CalledProcessError(result.returncode, command)
        if time.monotonic() + delay >= deadline:
            raise TimeoutError('Wireshark image download exceeded 30 minutes')
        print(f'Temporary registry failure; retrying Wireshark download in {delay}s.', flush=True)
        time.sleep(delay)


def validate(config):
    if config.get('version') != 1 or type(config.get('lab')) is not int or not 1 <= config['lab'] <= 16:
        raise ValueError('Invalid capture lab configuration')
    mac = config.get('capture_mac', '').lower()
    protected = {m.lower() for m in config.get('protected_macs', [])}
    if not re.fullmatch(r'(?:[0-9a-f]{2}:){5}[0-9a-f]{2}', mac) or len(protected) < 2 or mac in protected:
        raise ValueError('Capture MAC must differ from the recorded WAN/OOBM MACs')
    return mac


def compose(image):
    if not re.fullmatch(r'ghcr.io/linuxserver/wireshark@sha256:[0-9a-f]{64}', image):
        raise ValueError('Wireshark must be pinned by digest')
    return dict(name='cyberlab-capture', services={
        'wireshark': dict(image=image, container_name=CONTAINER, restart='unless-stopped',
            labels={'cyberlab.capture': OWNER}, cap_add=['NET_ADMIN'],
            networks=[NETWORK], shm_size='1gb',
            sysctls={'net.ipv6.conf.all.disable_ipv6': '1'},
            environment=dict(PUID='1000', PGID='1000', TZ='Europe/Copenhagen',
                SUBFOLDER='/wireshark/', DISABLE_IPV6='true'),
            volumes=[str(ROOT/'config')+':/config',
                     '/opt/guacamole/data/capture-files/content:/captures:ro',
                     '/opt/guacamole/data/capture-files/saved:/captures/saved']),
    }, networks={NETWORK: {'external': True, 'name': NETWORK}})


def network():
    result = run('docker', 'network', 'inspect', NETWORK, check=False)
    if result.returncode:
        run('docker', 'network', 'create', '--internal', '--label', 'cyberlab.capture='+OWNER, NETWORK)
    else:
        net = json.loads(result.stdout)[0]
        if not net.get('Internal') or net.get('Driver') != 'bridge' or net.get('Labels', {}).get('cyberlab.capture') != OWNER:
            raise RuntimeError('Capture GUI network exists without matching ownership/isolation')


def container():
    result = run('docker', 'inspect', CONTAINER, check=False)
    if result.returncode:
        return None
    item = json.loads(result.stdout)[0]
    if item['Config'].get('Labels', {}).get('cyberlab.capture') != OWNER:
        raise RuntimeError('Capture container exists without installer ownership')
    if set(item['NetworkSettings']['Networks']) != {NETWORK} or item['HostConfig'].get('Privileged'):
        raise RuntimeError('Capture container has unexpected networks or privileges')
    if item['HostConfig']['NetworkMode'] in ('host', 'none') or item['HostConfig'].get('PidMode') == 'host':
        raise RuntimeError('Capture container must have its own network/PID namespace')
    return item


def attach(config):
    """Recover a passed-through NIC by MAC after reboot or container recreation."""
    mac = validate(config)
    item = container()
    if not item or not item['State']['Running']:
        return False
    pid = str(item['State']['Pid'])
    ns = ('nsenter', '-t', pid, '-n', '--')
    inside = read_json(*ns, 'ip', '-j', 'address')
    found = [i for i in inside if i.get('address', '').lower() == mac]
    if not found:
        host = read_json('ip', '-j', 'address')
        candidates = [i for i in host if i.get('address', '').lower() == mac]
        if len(candidates) != 1:
            raise RuntimeError('Recorded capture NIC not found; WAN/OOBM are never substituted')
        nic = candidates[0]
        if nic.get('master') or any(a.get('family') == 'inet' or a.get('scope') == 'global' for a in nic.get('addr_info', [])):
            raise RuntimeError('Capture NIC has an address or master; refusing to move a live network interface')
        name = nic['ifname']
        # Detach link-local IPv6 before moving the dedicated capture interface.
        run('ip', 'link', 'set', 'dev', name, 'down')
        run('ip', 'address', 'flush', 'dev', name)
        run('ip', 'link', 'set', 'dev', name, 'netns', pid)
        inside = read_json(*ns, 'ip', '-j', 'address')
        found = [i for i in inside if i.get('address', '').lower() == mac]
    if len(found) != 1 or any(i['ifname'] == 'mirror0' and i.get('address', '').lower() != mac for i in inside):
        raise RuntimeError('Ambiguous capture interface or mirror0 name collision')
    if found[0]['ifname'] != 'mirror0':
        run(*ns, 'ip', 'link', 'set', 'dev', found[0]['ifname'], 'name', 'mirror0')
    run(*ns, 'sysctl', '-qw', 'net.ipv6.conf.mirror0.disable_ipv6=1')
    run(*ns, 'ip', 'address', 'flush', 'dev', 'mirror0')
    run(*ns, 'ip', 'link', 'set', 'dev', 'mirror0', 'up', 'promisc', 'on')
    run(*ns, 'ethtool', '-K', 'mirror0', 'gro', 'off', 'lro', 'off')
    # Nginx can be recreated independently of the capture Compose project.
    nginx = run('docker', 'inspect', 'cyberlab-nginx', check=False)
    if nginx.returncode == 0:
        proxy = json.loads(nginx.stdout)[0]
        if NETWORK not in proxy['NetworkSettings']['Networks']:
            run('docker', 'network', 'connect', NETWORK, 'cyberlab-nginx')
    return True


def restart_viewer(config):
    """Restart only the owned GUI container, then restore its dedicated NIC."""
    validate(config)
    if container() is None:
        raise RuntimeError('Wireshark container is missing; rerun capture installation')
    run('docker', 'restart', '--time', '5', CONTAINER)
    for attempt in range(20):
        if attach(config):
            return dict(restarted=True, interface='mirror0')
        time.sleep(0.5)
    raise RuntimeError('Wireshark restarted but capture attachment is not ready; retry shortly')


def install(config):
    validate(config)
    # Match the dedicated NIC by MAC before netplan's generated DHCP entries.
    # No host interface rename or global netplan apply can affect WAN/OOBM.
    net = Path('/etc/systemd/network/05-cyberlab-capture.network')
    net.parent.mkdir(parents=True, exist_ok=True)
    net.write_text('[Match]\nMACAddress='+validate(config)+'\n\n[Network]\n'
                   'DHCP=no\nLinkLocalAddressing=no\nIPv6AcceptRA=no\n')
    run('networkctl', 'reload')
    old = run('docker', 'inspect', 'cyberlab-wireshark', check=False)
    if old.returncode == 0 and json.loads(old.stdout)[0]['State']['Running']:
        raise RuntimeError('Stop the manual host-network prototype first: docker stop cyberlab-wireshark')
    network()
    container()  # Do not let Compose replace an unowned same-name container.
    ROOT.mkdir(parents=True, exist_ok=True)
    Path('/opt/guacamole/data/capture-files/content').mkdir(mode=0o755,parents=True,exist_ok=True)
    saved=Path('/opt/guacamole/data/capture-files/saved')
    saved.mkdir(mode=0o755,parents=True,exist_ok=True)
    os.chown(saved,1000,1000)
    # Create the nested mount point before mounting the upload directory read-only.
    Path('/opt/guacamole/data/capture-files/content/saved').mkdir(mode=0o755,exist_ok=True)
    prefs = ROOT/'config/.config/wireshark/preferences'
    prefs.parent.mkdir(parents=True, exist_ok=True)
    # Manage only capture selection/hiding. Preserve display filters and all
    # other user preferences while hiding optional remote/extcap sources too.
    lines=prefs.read_text().splitlines() if prefs.exists() else []
    lines=[line for line in lines if not line.startswith(('capture.device:','capture.devices_hide:'))]
    lines += ['capture.device: mirror0',
              'capture.devices_hide: eth0,lo,any,nflog,nfqueue,ciscodump,dpauxmon,randpkt,sshdump,udpdump,wifidump']
    prefs.write_text('\n'.join(lines)+'\n')
    os.chown(prefs.parent, 1000, 1000)
    os.chown(prefs, 1000, 1000)
    image = json.loads((ROOT/'image.json').read_text())['image']
    (ROOT/'compose.json').write_text(json.dumps(compose(image), indent=2)+'\n')
    pull_image()
    run('docker', 'compose', '-f', ROOT/'compose.json', 'up', '-d')
    unit_dir = Path('/etc/systemd/system')
    # Run outside the NAT helper's read-only mount namespace. Never relax the
    # NAT sandbox or run its Docker/nsenter child inside that sandbox.
    (unit_dir/RESTART_UNIT).write_text(restart_service())
    (unit_dir/'cyberlab-capture.service').write_text('''[Unit]
Description=Attach only the registered MIRROR NIC to the isolated Wireshark container
After=docker.service
Requires=docker.service
ConditionPathExists=/etc/cyberlab-capture.json
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /opt/cyberlab-capture/runtime.py reconcile
TimeoutStartSec=120
''')
    (unit_dir/'cyberlab-capture.timer').write_text('''[Unit]
Description=Recover CyberLab capture after Docker restarts and container recreation
[Timer]
OnBootSec=15
OnUnitInactiveSec=10
Unit=cyberlab-capture.service
[Install]
WantedBy=timers.target
''')
    run('systemctl', 'daemon-reload')
    run('systemctl', 'enable', '--now', 'cyberlab-capture.timer')
    run('systemctl', 'start', 'cyberlab-capture.service')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('install', 'reconcile', 'restart-viewer'))
    args = parser.parse_args()
    if os.geteuid() != 0:
        parser.error('Run as root inside GuacVM')
    import fcntl
    with LOCK.open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        config = json.loads(CONFIG.read_text())
        if args.command == 'install':
            # The service acquires this same lock; do not hold it while waiting.
            fcntl.flock(lock, fcntl.LOCK_UN)
            install(config)
        elif args.command == 'restart-viewer':
            print(json.dumps(restart_viewer(config)))
        elif not attach(config):
            print('Capture container is not running; no interface moved.')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as error:
        print('Capture setup failed: '+str(error), file=sys.stderr)
        sys.exit(1)

"""Per-lab OOBM VNC access to the owned Android VM, using Proxmox's VNC proxy."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socketserver
import subprocess
import threading
import uuid

STATE = Path('/var/lib/cyberlab-android')
LIB = Path('/usr/local/lib/cyberlab-android')
OWNER = 'android-ztd-v1'
ENDPOINT = '172.20.0.240'
PORT = 5900


def command(args, **kwargs):
    return subprocess.run([str(x) for x in args], check=True, capture_output=True,
                          text=True, timeout=60, **kwargs).stdout.strip()


def atomic(path, value):
    import tempfile
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.android-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(value, stream, indent=2); stream.write('\n')
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary): os.unlink(temporary)


def validate(state):
    lab, vmid = state.get('lab'), state.get('vmid')
    if state.get('owner') != OWNER or type(lab) is not int or not 1 <= lab <= 16:
        raise ValueError('Invalid Android console ownership state')
    if type(vmid) is not int or not lab*1000 <= vmid < lab*1000+900:
        raise ValueError('Android VMID does not belong to this lab')
    if not re.fullmatch(r'[A-Za-z0-9_-]{8}', state.get('vnc_password', '')):
        raise ValueError('Invalid Android VNC credential')
    if str(uuid.UUID(state.get('vm_uuid', ''))) != state['vm_uuid']:
        raise ValueError('Invalid Android VM identity')
    return state


def identity(lab):
    if type(lab) is not int or not 1 <= lab <= 16:
        raise ValueError('Lab must be 1..16')
    return dict(namespace=f'cyberlab-android-{lab}', cable=f'CA{lab}_OOBM',
                bridge=f'lab{lab}_oobm', unit=f'cyberlab-android-console-{lab}')


def owned_vm(state):
    validate(state)
    config = command(['qm', 'config', state['vmid']])
    values = {}
    for line in config.splitlines():
        if line.startswith('['): break
        if ': ' in line:
            key, value = line.split(': ', 1); values[key] = value
    if values.get('name') != f'lab{state["lab"]}-android01':
        raise ValueError('Android VM name/ownership changed')
    if 'uuid='+state['vm_uuid'] not in values.get('smbios1', '').split(','):
        raise ValueError('Android VM identity changed; refusing to proxy a replacement VM')
    if 'bridge='+identity(state['lab'])['bridge'] not in values.get('net1', '').split(','):
        raise ValueError('Android VM lacks its OOBM net1 cable')
    return values


def prepare(state):
    """Never add repeated lab IPs to the host's shared routing namespace."""
    validate(state)
    owned_vm(state)
    item = identity(state['lab'])
    command(['ovs-vsctl', 'br-exists', item['bridge']])
    namespaces = {line.split()[0] for line in command(['ip', 'netns', 'list']).splitlines() if line.strip()}
    if item['namespace'] in namespaces:
        # A namespace is reusable only with our exact owned cable.
        owner = command(['ovs-vsctl', '--if-exists', 'get', 'Interface', item['cable'], 'external_ids:cyberlab-owner'])
        if owner.strip('"') != OWNER:
            raise ValueError('Existing Android namespace/cable is not owned by this installer')
        if command(['ovs-vsctl', 'port-to-br', item['cable']]) != item['bridge']:
            raise ValueError('Android management cable belongs to another bridge')
    else:
        # Do not silently adopt a foreign host interface of the same name.
        existing = subprocess.run(['ip', 'link', 'show', 'dev', item['cable']], capture_output=True)
        if existing.returncode == 0:
            raise ValueError('Android console cable name already exists')
        # OVS keeps its port record across a host reboot; the veth and namespace
        # are runtime objects and are recreated by this service.
        recorded = command(['ovs-vsctl','--if-exists','get','Interface',item['cable'],'external_ids:cyberlab-owner'])
        if recorded and recorded.strip('"') != OWNER:
            raise ValueError('Existing OVS management port has another owner')
        if recorded and command(['ovs-vsctl','port-to-br',item['cable']]) != item['bridge']:
            raise ValueError('Recorded management port belongs to another bridge')
        if recorded:
            command(['ovs-vsctl','del-port',item['bridge'],item['cable']])
        command(['ip', 'netns', 'add', item['namespace']])
        command(['ip', 'link', 'add', item['cable'], 'type', 'veth', 'peer',
                 'name', 'mgmt0', 'netns', item['namespace']])
        command(['ovs-vsctl', '--may-exist', 'add-port', item['bridge'], item['cable'], '--',
                 'set', 'Interface', item['cable'], 'external_ids:cyberlab-owner='+OWNER])
    command(['ip', 'link', 'set', 'dev', item['cable'], 'up'])
    prefix = ['ip', 'netns', 'exec', item['namespace']]
    command(prefix+['ip', 'link', 'set', 'lo', 'up'])
    # Keep the endpoint MAC stable across host reboots, including GuacVM's ARP
    # cache. This is separate from both Android NICs' deterministic MACs.
    command(prefix+['ip','link','set','mgmt0','address',f'02:cb:fc:00:00:{state["lab"]:02x}'])
    command(prefix+['ip', 'link', 'set', 'mgmt0', 'up'])
    command(prefix+['ip', 'address', 'replace', ENDPOINT+'/24', 'dev', 'mgmt0'])
    command(prefix+['sysctl', '-q', '-w', 'net.ipv4.ip_forward=0'])
    routes = json.loads(command(prefix+['ip', '-j', 'route', 'show', 'default']))
    if routes:
        raise ValueError('Android console namespace must not have a default route')


def create_state(lab, vmid, vm_uuid):
    state = dict(owner=OWNER, lab=lab, vmid=vmid, vm_uuid=vm_uuid,
                 vnc_password=secrets.token_urlsafe(6), ready=False)
    validate(state)
    path = STATE/f'lab{lab}.json'
    if path.exists():
        previous = validate(json.loads(path.read_text(encoding='utf-8')))
        if previous['vmid'] != vmid or previous['vm_uuid'] != vm_uuid:
            raise ValueError('Another Android VM owns this lab console state')
        return previous
    atomic(path, state)
    return state


def install(state):
    validate(state)
    LIB.mkdir(parents=True, exist_ok=True)
    target = LIB/'console_proxy.py'
    shutil.copyfile(Path(__file__), target)
    os.chmod(target, 0o644)
    item = identity(state['lab'])
    path = STATE/f'lab{state["lab"]}.json'
    unit = f'''[Unit]
Description=CyberLab Android OOBM VNC console, lab {state['lab']}
After=network-online.target openvswitch-switch.service pve-cluster.service
Wants=network-online.target

[Service]
Type=simple
ExecStartPre=/usr/bin/python3 {target} prepare --state {path}
ExecStart=/usr/sbin/ip netns exec {item['namespace']} /usr/bin/python3 {target} serve --state {path}
Restart=on-failure
RestartSec=5
KillMode=control-group
NoNewPrivileges=true
ProtectHome=true
PrivateTmp=true
UMask=0077

[Install]
WantedBy=multi-user.target
'''
    unit_path = Path('/etc/systemd/system')/(item['unit']+'.service')
    if unit_path.exists() and 'CyberLab Android OOBM VNC console' not in unit_path.read_text(encoding='utf-8'):
        raise ValueError('Existing console service is not installer-owned')
    unit_path.write_text(unit, encoding='utf-8')
    command(['systemctl', 'daemon-reload'])
    command(['systemctl', 'enable', '--now', item['unit']])
    command(['systemctl', 'is-active', '--quiet', item['unit']])


def serve(state):
    validate(state)
    limit = threading.BoundedSemaphore(4)
    class Handler(socketserver.BaseRequestHandler):
        def handle(self):
            # Only this lab's GuacVM and an in-namespace local health probe.
            if self.client_address[0] not in ('172.20.0.1', ENDPOINT):
                return
            if not limit.acquire(blocking=False):
                return
            try:
                owned_vm(state)
                env = dict(os.environ, LC_PVE_TICKET=state['vnc_password'])
                # Proxmox sets a 30-second VNC authentication ticket per new
                # connection, then carries RFB on stdin/stdout. No API login or
                # Proxmox credentials are given to students or Guacamole.
                with subprocess.Popen(['qm', 'vncproxy', str(state['vmid'])],
                        stdin=self.request, stdout=self.request, stderr=subprocess.DEVNULL, env=env) as process:
                    try:
                        process.wait(timeout=8*3600)
                    except subprocess.TimeoutExpired:
                        process.terminate(); process.wait(timeout=10)
            except (ValueError, OSError, subprocess.SubprocessError):
                # Do not log state, environment or credential-bearing streams.
                pass
            finally:
                limit.release()
    class Server(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True
    with Server((ENDPOINT, PORT), Handler) as server:
        server.serve_forever()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('prepare', 'serve'))
    parser.add_argument('--state', type=Path, required=True)
    args = parser.parse_args()
    try:
        state = validate(json.loads(args.state.read_text(encoding='utf-8')))
        prepare(state) if args.command == 'prepare' else serve(state)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f'Android console stopped: {error}\n')

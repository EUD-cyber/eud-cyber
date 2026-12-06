#!/usr/bin/env python3
"""Installer-owned MIRROR cable and transport on Proxmox. No source-port mirroring."""
import argparse
import base64
import hashlib
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

STATE = Path('/var/lib/cyberlab-capture')
INTERFACES = Path('/etc/network/interfaces')
VM_CONFIGS = Path('/etc/pve/qemu-server')
SWITCH_STATE = Path('/var/lib/cyberlab-switches')
COOKIE = '0x57495245'
OWNER = 'net05-v1'
LIB = Path('/usr/local/lib/cyberlab-capture')
SWITCH_REQUIRED = 'Installér SONiC-switchen, før du installerer GuacVM med Wireshark.'


def run(*args, check=True, timeout=120):
    return subprocess.run([str(x) for x in args], check=check, capture_output=True,
                          text=True, timeout=timeout)


def atomic(path, content, mode=0o600):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix='.capture-')
    try:
        with os.fdopen(fd, 'w',encoding='utf-8',newline='\n') as stream:
            stream.write(content)
        os.chmod(temp, mode)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def config(vmid):
    result = {}
    for line in run('qm', 'config', vmid).stdout.splitlines():
        if line.startswith('['):
            break
        if ': ' in line:
            key, value = line.split(': ', 1)
            result[key] = value
    return result


def bridge(nic):
    return next((part[7:] for part in nic.split(',') if part.startswith('bridge=')), '')


def mac(nic):
    value = nic.split(',')[0].split('=', 1)[-1].lower()
    if not re.fullmatch(r'(?:[0-9a-f]{2}:){5}[0-9a-f]{2}', value):
        raise ValueError('NIC has no valid MAC address')
    return value


def new_mac():
    return '02:'+':'.join(f'{n:02x}' for n in os.urandom(5))


def identity(lab):
    if type(lab) is not int or not 1 <= lab <= 16:
        raise ValueError('Lab must be 1..16')
    name = 'SW_LAN1' if lab == 1 else f'L{lab}_SW1'
    return name, name+'_MIRROR'


def validate(state):
    name, cable = identity(state.get('lab'))
    lab = state['lab']
    if (state.get('version') != 1 or state.get('name') != name or state.get('bridge') != cable
            or type(state.get('switch_vmid')) is not int
            or not lab*1000+901 <= state['switch_vmid'] < (lab+1)*1000):
        raise ValueError('Invalid capture ownership state')
    if state.get('guac_vmid') is not None and (type(state['guac_vmid']) is not int
            or not lab*1000 <= state['guac_vmid'] < lab*1000+901):
        raise ValueError('Invalid GuacVM capture ownership')
    return state


def stanza(cable):
    return f'auto {cable}\niface {cable} inet manual\n    ovs_type OVSBridge\n'


def network_text(text, cable, owned):
    if re.search(r'^iface\s+'+re.escape(cable)+r'\s', text, re.M):
        if not owned:
            raise ValueError('Unowned persistent MIRROR interface; review it before installation')
        match = re.search(r'^iface '+re.escape(cable)+r' inet manual\s*\n((?:[ \t]+[^\n]*\n|\n|#[^\n]*\n)*)', text, re.M)
        if not match or [x.strip() for x in match[1].splitlines() if x.strip() and not x.lstrip().startswith('#')] != ['ovs_type OVSBridge']:
            raise ValueError('MIRROR interface contains unexpected configuration')
        if not re.search(r'^auto\s+.*\b'+re.escape(cable)+r'\b', text, re.M):
            raise ValueError('MIRROR interface is not automatic')
        return text
    return text.rstrip()+'\n\n# CyberLab dedicated capture cable\n'+stanza(cable)


def check_vm(state, guac=False):
    lab = state['lab']
    vmid = state['guac_vmid' if guac else 'switch_vmid']
    data = config(vmid)
    expected = f'lab{lab}-guacvm' if guac else f'lab{lab}-sonicsw01'
    mgmt = 'net1' if guac else 'net0'
    if data.get('name') != expected or bridge(data.get(mgmt, '')) != f'lab{lab}_oobm':
        raise ValueError('VM name/OOBM does not match the capture lab: '+str(vmid))
    return data


def check_ports(state):
    expected = {f'tap{state["switch_vmid"]}i21'}
    if state.get('guac_vmid'):
        expected.add(f'tap{state["guac_vmid"]}i2')
    live = set(run('ovs-vsctl', 'list-ports', state['bridge']).stdout.split())
    if live - expected:
        raise ValueError('Unexpected live interface on dedicated MIRROR cable: '+', '.join(live-expected))
    # Include snapshots and inactive VM configurations; capture cables are exclusive.
    for file in VM_CONFIGS.glob('*.conf'):
        for line in file.read_text().splitlines():
            match = re.match(r'(net[0-9]+): (.*)', line)
            if match and bridge(match[2]) == state['bridge']:
                allowed = (file.stem == str(state['switch_vmid']) and match[1] == 'net21') or (
                    file.stem == str(state.get('guac_vmid')) and match[1] == 'net2')
                if not allowed:
                    raise ValueError('Another VM/NIC references the MIRROR cable: '+file.name)


def load(lab):
    return validate(json.loads((STATE/f'lab{lab}.json').read_text()))


def save(state):
    validate(state)
    atomic(STATE/f'lab{state["lab"]}.json', json.dumps(state, indent=2)+'\n')


def host_service():
    LIB.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).resolve()
    if source != LIB/'host.py':
        atomic(LIB/'host.py', source.read_text(), 0o755)
    units = Path('/etc/systemd/system')
    atomic(units/'cyberlab-capture-transport.service', '''[Unit]
Description=Restore installer-owned CyberLab MIRROR cable forwarding
After=openvswitch-switch.service
Requires=openvswitch-switch.service
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /usr/local/lib/cyberlab-capture/host.py reconcile
TimeoutStartSec=120
''', 0o644)
    atomic(units/'cyberlab-capture-transport.timer', '''[Unit]
Description=Recover capture transport after VM and OVS restarts
[Timer]
OnBootSec=15
OnUnitInactiveSec=10
Unit=cyberlab-capture-transport.service
[Install]
WantedBy=timers.target
''', 0o644)
    run('systemctl', 'daemon-reload')
    run('systemctl', 'enable', '--now', 'cyberlab-capture-transport.timer')


def prepare_switch(lab, vmid, adopt_guac=None):
    name, cable = identity(lab)
    path = STATE/f'lab{lab}.json'
    old = load(lab) if path.exists() else None
    state = old or dict(version=1, lab=lab, name=name, bridge=cable, switch_vmid=vmid)
    if state['switch_vmid'] != vmid:
        raise ValueError('Capture cable belongs to another switch VMID')
    data = check_vm(state)
    if adopt_guac is not None:
        if old:
            raise ValueError('Adoption is only for the unowned manual prototype, not an existing installation')
        state['guac_vmid'] = adopt_guac
        guac = check_vm(state, guac=True)
        if bridge(guac.get('net2', '')) != cable or bridge(data.get('net21', '')) != cable:
            raise ValueError('Prototype adoption requires exactly switch net21 and GuacVM net2 on MIRROR')
        state.update(switch_mac=mac(data['net21']), capture_mac=mac(guac['net2']),
                     protected_macs=[mac(guac['net0']), mac(guac['net1'])])
        if state['capture_mac'] in state['protected_macs']:
            raise ValueError('Prototype capture NIC is WAN/OOBM')
        validate(state)
    if 'net21' in data and (not (old or adopt_guac) or bridge(data['net21']) != cable):
        raise ValueError('Switch net21 is occupied; no existing NIC replaced')
    if INTERFACES.with_name('interfaces.new').exists():
        raise ValueError('Apply/revert pending Proxmox network changes first')
    original = INTERFACES.read_text()
    updated = network_text(original, cable, bool(old or adopt_guac))
    for file in INTERFACES.parent.joinpath('interfaces.d').glob('*'):
        if file.is_file() and re.search(r'^(?:auto|iface)\s+.*\b'+re.escape(cable)+r'\b', file.read_text(), re.M):
            raise ValueError('MIRROR cable is also configured in '+str(file))
    exists = run('ovs-vsctl', 'br-exists', cable, check=False)
    if exists.returncode == 0:
        owner = run('ovs-vsctl', '--if-exists', 'get', 'Bridge', cable, 'external_ids:cyberlab_capture').stdout.strip().strip('"')
        if not (old or adopt_guac) or owner not in (f'lab{lab}', '', '[]'):
            raise ValueError('Unowned MIRROR bridge; manual prototype must be removed before installation')
        check_ports(state)
    elif exists.returncode != 2:
        raise RuntimeError('Cannot inspect MIRROR bridge')
    backup = STATE/'backups'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    atomic(backup/'interfaces', original)
    atomic(backup/'switch.conf', run('qm', 'config', vmid).stdout)
    if 'net21' not in data:
        state['switch_mac'] = new_mac()
    save(state)  # Journal ownership before any cable/NIC mutation; safe to retry.
    atomic(INTERFACES, updated, INTERFACES.stat().st_mode & 0o777)
    run('ovs-vsctl', '--may-exist', 'add-br', cable, '--', 'set', 'Bridge', cable,
        f'external_ids:cyberlab_capture=lab{lab}')
    run('ip', 'link', 'set', cable, 'up')
    if 'net21' not in data:
        run('qm', 'set', vmid, '--net21', f'e1000e={state["switch_mac"]},bridge={cable},firewall=0')
    if mac(config(vmid)['net21']) != state['switch_mac']:
        raise ValueError('Switch capture MAC differs from the installation journal')
    save(state)
    host_service()
    return state


def prepare_guac(lab, vmid):
    state = load(lab)
    if state.get('guac_vmid') not in (None, vmid):
        previous = state['guac_vmid']
        guests = json.loads(run('pvesh', 'get', '/cluster/resources', '--type', 'vm', '--output-format', 'json').stdout)
        if any(g.get('vmid') == previous for g in guests) or (VM_CONFIGS/f'{previous}.conf').exists():
            raise ValueError('Capture cable already belongs to another GuacVM')
        check_ports(state)  # No surviving old tap/snapshot may be reassigned.
        state.pop('capture_mac', None)
        state.pop('protected_macs', None)
    state['guac_vmid'] = vmid
    data = check_vm(state, guac=True)
    if 'net2' in data and (not state.get('capture_mac') or bridge(data['net2']) != state['bridge']
                           or mac(data['net2']) != state['capture_mac']):
        raise ValueError('GuacVM net2 is occupied; no existing NIC replaced')
    check_ports(state)
    state['protected_macs'] = [mac(data['net0']), mac(data['net1'])]
    if 'net2' not in data:
        state['capture_mac'] = new_mac()
    save(state)
    if 'net2' not in data:
        run('qm', 'set', vmid, '--net2', f'virtio={state["capture_mac"]},bridge={state["bridge"]},firewall=0')
    if mac(config(vmid)['net2']) != state['capture_mac']:
        raise ValueError('GuacVM capture MAC differs from the installation journal')
    if state['capture_mac'] in state['protected_macs']:
        raise ValueError('Capture NIC must not be WAN/OOBM')
    save(state)
    return state


def capture_credentials(state):
    """Read existing host credentials without configuring or contacting SONiC."""
    lab=state['lab']
    if state.get('control_ready') is not True:
        raise ValueError(SWITCH_REQUIRED)
    keys=STATE/'keys'
    try:
        ssh=dict(private_key=(keys/f'lab{lab}_ed25519').read_text(),
                 known_hosts=(keys/f'lab{lab}_known_hosts').read_text())
    except FileNotFoundError:
        raise ValueError(SWITCH_REQUIRED) from None
    if not ssh['private_key'].strip() or not ssh['known_hosts'].strip() or not state.get('switch_address'):
        raise ValueError(SWITCH_REQUIRED)
    return ssh


def check_guac(lab):
    """Read-only preflight for Single GuacVM with explicitly selected capture."""
    try:
        state = load(lab)
    except FileNotFoundError:
        raise ValueError(SWITCH_REQUIRED) from None
    switch_state = SWITCH_STATE/(state['name']+'.json')
    try:
        topology = json.loads(switch_state.read_text())
    except FileNotFoundError:
        raise ValueError(SWITCH_REQUIRED) from None
    if (topology.get('ready') is not True or topology.get('topology') != 'single-20-v1'
            or topology.get('switch_vmid') != state['switch_vmid']):
        raise ValueError(SWITCH_REQUIRED)
    # This preflight must not finish switch setup on behalf of GuacVM.
    capture_credentials(state)
    data = check_vm(state)
    if bridge(data.get('net21', '')) != state['bridge'] or mac(data['net21']) != state.get('switch_mac'):
        raise ValueError(SWITCH_REQUIRED)
    original = INTERFACES.read_text()
    if network_text(original, state['bridge'], True) != original:
        raise ValueError(SWITCH_REQUIRED)
    exists=run('ovs-vsctl', 'br-exists', state['bridge'],check=False)
    if exists.returncode==2:
        raise ValueError(SWITCH_REQUIRED)
    if exists.returncode:
        raise RuntimeError('Cannot inspect MIRROR bridge')
    owner = run('ovs-vsctl', '--if-exists', 'get', 'Bridge', state['bridge'], 'external_ids:cyberlab_capture').stdout.strip().strip('"')
    if owner not in (f'lab{lab}', '', '[]'):
        raise ValueError('MIRROR bridge belongs to another capture installation')
    check_ports(state)
    # A previous GuacVM must be deleted, including any moved cluster instance,
    # before replacement. Never silently transfer a cable from a live VM.
    guests = json.loads(run('pvesh', 'get', '/cluster/resources', '--type', 'vm', '--output-format', 'json').stdout)
    if any(g.get('vmid') == state.get('guac_vmid') for g in guests):
        raise ValueError('The previous capture GuacVM still exists; remove it before a Single VM replacement')
    print('SONiC MIRROR is ready. GuacVM IP/gateway/DNS will still be selected normally.')


def reconcile(state):
    validate(state)
    if not state.get('capture_mac'):
        return
    sw = check_vm(state)
    guac = check_vm(state, guac=True)
    for data, nic, expected in ((sw, 'net21', state['switch_mac']), (guac, 'net2', state['capture_mac'])):
        if bridge(data.get(nic, '')) != state['bridge'] or mac(data[nic]) != expected:
            raise ValueError('Capture NIC changed; transport not applied')
    network_text(INTERFACES.read_text(), state['bridge'], True)
    # ifreload can recreate the bridge and lose OVS metadata; the unchanged
    # persistent stanza, VM mapping and MACs prove ownership before restoring it.
    owner = run('ovs-vsctl', '--if-exists', 'get', 'Bridge', state['bridge'], 'external_ids:cyberlab_capture').stdout.strip().strip('"')
    if owner not in (f'lab{state["lab"]}', '', '[]'):
        raise ValueError('Foreign capture bridge ownership')
    check_ports(state)
    cable = state['bridge']
    run('ovs-vsctl', 'set', 'Bridge', cable, f'external_ids:cyberlab_capture=lab{state["lab"]}')
    # A default drop makes stopped/missing peers fail closed, even if OVS also
    # has its initial NORMAL flow. No learning is used on the monitor cable.
    source = run('ovs-vsctl', '--if-exists', 'get', 'Interface', f'tap{state["switch_vmid"]}i21', 'ofport').stdout.strip()
    target = run('ovs-vsctl', '--if-exists', 'get', 'Interface', f'tap{state["guac_vmid"]}i2', 'ofport').stdout.strip()
    rules = [f'flow delete cookie={COOKIE}/-1',
             f'flow add cookie={COOKIE},priority=20000,actions=drop']
    if source.isdigit() and target.isdigit() and int(source) > 0 and int(target) > 0:
        rules += [f'flow add cookie={COOKIE},priority=30000,in_port={target},actions=drop',
                  f'flow add cookie={COOKIE},priority=30000,in_port={source},actions=output:{target}']
    # Atomically replace only our cookie, including when a VM gets a new ofport.
    run('ovs-vsctl', 'set', 'Bridge', cable, 'protocols=OpenFlow10,OpenFlow13,OpenFlow14')
    with tempfile.TemporaryDirectory(prefix='cyberlab-capture-') as directory:
        file = Path(directory)/'transport.flows'
        file.write_text('\n'.join(rules)+'\n')
        run('ovs-ofctl', '-O', 'OpenFlow14', 'bundle', cable, file)


def guest_exec(vmid, code, timeout=120):
    result = json.loads(run('qm', 'guest', 'exec', vmid, '--timeout', timeout, '--',
        '/usr/bin/python3', '-c', code, timeout=timeout+30).stdout)
    if not result.get('exited') or result.get('exitcode'):
        raise RuntimeError('GuacVM capture bootstrap failed: '+result.get('err-data', '')[-2000:])
    return result.get('out-data', '')


def guac_bootstrap(lab, snapshot=None):
    state=load(lab)
    ssh=capture_credentials(state)
    assets = Path(__file__).resolve().parents[1]/'GUACVM/capture'
    def content(name):
        if snapshot is None:return (assets.parent/name).read_text(encoding='utf-8')
        if name not in snapshot['files']:raise ValueError('Missing capture asset in prepared GuacVM snapshot: '+name)
        return base64.b64decode(snapshot['files'][name],validate=True).decode('utf-8')
    payload = {'config': state, 'runtime': content('capture/runtime.py'),
               'image': content('capture/image.json'),
               'nginx': content('capture/nginx-location.conf'),
               'nginx_files':content('capture/nginx-files.conf'),
               'control': content('capture/control.py'), 'ssh':ssh,
               'nat_manager': content('scripts/nat_manager.py'),
               'api': {name:content('topology-api/'+name) for name in ('app.py','capture_api.py','capture_files.py')},
               'web':{name:content('nginx/web/'+name) for name in ('capture-nav.js','capture.js','capture-files.js','capture.css','pages/capture.html')}}
    encoded = base64.b64encode(json.dumps(payload).encode()).decode()
    code = '''import base64,json,os,subprocess
from pathlib import Path
p=json.loads(base64.b64decode('%s'))
root=Path('/opt/cyberlab-capture');root.mkdir(parents=True,exist_ok=True)
nginx=Path('/opt/guacamole/nginx/nginx.conf')
text=nginx.read_text()
old_fragment=p['nginx'].replace('# NET-05 optional GUI; browser access follows the trusted lab portal.','# NET-05 optional GUI; the upstream supplies its own lab basic authentication.')
if old_fragment in text and p['nginx'] not in text:
    nginx.write_text(text.replace(old_fragment,p['nginx'],1));text=nginx.read_text()
if p['nginx'] not in text:
    if 'location ^~ /wireshark/' in text or '# Cyberlab static frontend' not in text:
        raise RuntimeError('Existing nginx configuration needs review before adding capture')
    backup=nginx.with_suffix('.conf.before-capture')
    if not backup.exists(): backup.write_text(text)
    nginx.write_text(text.replace('    # Cyberlab static frontend',p['nginx']+'\\n    # Cyberlab static frontend',1))
for name,key in [('runtime.py','runtime'),('image.json','image')]:
    target=root/name;target.write_text(p[key]);target.chmod(0o600)
text=nginx.read_text()
if p['nginx_files'] not in text:
    if 'location ^~ /api/capture/files' in text or '# Cyberlab static frontend' not in text:
        raise RuntimeError('Existing nginx upload configuration needs review')
    nginx.write_text(text.replace('    # Cyberlab static frontend',p['nginx_files']+'\\n    # Cyberlab static frontend',1))
target=Path('/etc/cyberlab-capture.json');target.write_text(json.dumps(p['config']));target.chmod(0o600)
for name,text in [('control.py',p['control']),('id_ed25519',p['ssh']['private_key']),('known_hosts',p['ssh']['known_hosts'])]:
    target=root/name;target.write_text(text);target.chmod(0o600)
target=Path('/opt/guacamole/scripts/nat_manager.py')
backup=target.with_suffix('.py.before-capture')
if target.exists() and not backup.exists(): backup.write_text(target.read_text())
target.write_text(p['nat_manager']);target.chmod(0o755)
for name,text in p['api'].items():
    target=Path('/opt/guacamole/topology-api')/name
    backup=target.with_suffix('.py.before-capture')
    if target.exists() and not backup.exists(): backup.write_text(target.read_text())
    target.write_text(text)
web=Path('/opt/guacamole/nginx/web')
for name,text in p['web'].items():
    target=web/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(text)
for target in [web/'index.html',*list((web/'pages').glob('*.html'))]:
    text=target.read_text()
    if '/capture-nav.js' not in text:
        target.write_text(text.replace('</body>','<script src="/capture-nav.js" defer></script></body>'))
if subprocess.run(['which','ethtool'],stdout=subprocess.DEVNULL).returncode:
    subprocess.run(['apt-get','update'],check=True,timeout=600)
    subprocess.run(['apt-get','install','-y','ethtool'],check=True,timeout=600)
subprocess.run(['/usr/bin/python3',str(root/'runtime.py'),'install'],check=True,timeout=2000)
subprocess.run(['systemctl','restart','guac-nat-api'],check=True)
subprocess.run(['docker','restart','cyberlab-topology-api'],check=True,timeout=120)
subprocess.run(['docker','exec','cyberlab-nginx','nginx','-t'],check=True)
subprocess.run(['docker','exec','cyberlab-nginx','nginx','-s','reload'],check=True)
data=Path('/opt/guacamole/data/capture-installation.json')
data.write_text(json.dumps({'version':1,'enabled':True,'lab':p['config']['lab'],'interface':'mirror0','gui':'/wireshark/'}))
import ssl,time,urllib.request
context=ssl._create_unverified_context()
for attempt in range(180):
    try:
        with urllib.request.urlopen('https://127.0.0.1/api/capture',context=context,timeout=3) as r:
            if not json.load(r).get('enabled'): raise RuntimeError('Capture API is not enabled')
        with urllib.request.urlopen('https://127.0.0.1/wireshark/',context=context,timeout=3) as r:
            if r.status!=200: raise RuntimeError('Wireshark GUI is not ready')
        break
    except Exception:
        if attempt==179: raise RuntimeError('Capture API or Wireshark GUI failed readiness checks; inspect cloud-init-output.log')
        time.sleep(1)
''' % encoded
    return state,code


def configure_guac(lab):
    state,code=guac_bootstrap(lab)
    guest_exec(state['guac_vmid'],code,timeout=3000)
    host_service()
    reconcile(state)
    print('Capture ready; GUI: https://GUACVM/wireshark/. No source mirroring rules were created.')


def render_guac(lab,snippet):
    source=snippet.read_text(encoding='utf-8')
    if source.count('\nruncmd:\n')!=1 or 'path: /opt/cyberlab-capture/bootstrap.py' in source:
        raise ValueError('Expected a freshly rendered GuacVM cloud-init snippet')
    match=re.search(r'^# CYBERLAB_GUAC_ASSETS ([A-Za-z0-9+/=]+)$',source,re.M)
    if not match:raise ValueError('Prepare GuacVM user-data before adding capture components')
    snapshot=json.loads(base64.b64decode(match[1],validate=True))
    if snapshot.get('version')!=1 or snapshot.get('sha256')!=hashlib.sha256(json.dumps(snapshot['files'],sort_keys=True).encode()).hexdigest():
        raise ValueError('Prepared GuacVM asset snapshot is invalid')
    state,code=guac_bootstrap(lab,snapshot)
    entry='\n  - path: /opt/cyberlab-capture/bootstrap.py\n    owner: root:root\n    permissions: "0600"\n    encoding: b64\n    content: '+base64.b64encode(code.encode()).decode()+'\n'
    atomic(snippet,source.replace('\nruncmd:\n',entry+'\nruncmd:\n',1))
    host_service()
    print('Wireshark and GuacVM capture components included in first-boot installation.')


def inventory(state):
    """Current Proxmox VM names/NIC attachments, scoped to this lab's data cables."""
    prefix=state['name']+'_Eth'
    cables={prefix+str(n):f'Ethernet{n}' for n in range(0,80,4)}
    result={port:[] for port in cables.values()}
    for path in VM_CONFIGS.glob('*.conf'):
        vmid=int(path.stem)
        if vmid==state['switch_vmid'] or not state['lab']*1000<=vmid<(state['lab']+1)*1000: continue
        values={}
        for line in path.read_text().splitlines():
            if line.startswith('['): break
            if ': ' in line:
                key,value=line.split(': ',1);values[key]=value
        for key,value in values.items():
            if re.fullmatch(r'net[0-9]+',key) and bridge(value) in cables:
                result[cables[bridge(value)]].append(dict(vmid=vmid,name=values.get('name',str(vmid)),nic=key))
    return dict(version=1,lab=state['lab'],observed_at=datetime.now(timezone.utc).isoformat(),ports=result)


def publish_inventory(state):
    if not state.get('control_ready') or not state.get('guac_vmid'): return
    payload=base64.b64encode(json.dumps(inventory(state)).encode()).decode()
    code="import base64,os;from pathlib import Path;p=Path('/var/lib/cyberlab-capture');p.mkdir(mode=0o700,parents=True,exist_ok=True);t=p/'inventory.tmp';t.write_bytes(base64.b64decode('"+payload+"'));t.chmod(0o600);os.replace(t,p/'port-inventory.json')"
    guest_exec(state['guac_vmid'],code,timeout=10)


def remove(lab):
    """Remove an empty owned cable only after both VMs and their snapshots are gone."""
    state = load(lab)
    inventory = json.loads(run('pvesh', 'get', '/cluster/resources', '--type', 'vm', '--output-format', 'json').stdout)
    ids = {int(g['vmid']) for g in inventory}
    if state['switch_vmid'] in ids or state.get('guac_vmid') in ids:
        raise ValueError('Capture cleanup requires both owned VMs to be deleted first; no VM or disk is deleted here')
    original = INTERFACES.read_text()
    network_text(original, state['bridge'], True)
    if INTERFACES.with_name('interfaces.new').exists():
        raise ValueError('Apply/revert pending Proxmox network changes first')
    exists = run('ovs-vsctl', 'br-exists', state['bridge'], check=False)
    if exists.returncode == 0:
        owner = run('ovs-vsctl', '--if-exists', 'get', 'Bridge', state['bridge'], 'external_ids:cyberlab_capture').stdout.strip().strip('"')
        if owner != f'lab{lab}' or run('ovs-vsctl', 'list-ports', state['bridge']).stdout.strip():
            raise ValueError('MIRROR bridge is foreign or still has live ports')
    elif exists.returncode != 2:
        raise RuntimeError('Cannot inspect MIRROR bridge')
    for file in VM_CONFIGS.glob('*.conf'):
        if any(bridge(line.split(': ', 1)[1]) == state['bridge'] for line in file.read_text().splitlines()
               if re.match(r'net\d+: ', line)):
            raise ValueError('A VM or snapshot still references the MIRROR cable: '+file.name)
    cable = re.escape(state['bridge'])
    cleaned = re.sub(r'^auto '+cable+r'\niface '+cable+r' inet manual\n    ovs_type OVSBridge\n', '', original, flags=re.M)
    if cleaned == original:
        raise ValueError('MIRROR stanza was reformatted; review it before cleanup')
    atomic(STATE/'backups'/f'cleanup-lab{lab}-interfaces', original)
    if exists.returncode == 0:
        run('ovs-vsctl', 'del-br', state['bridge'])
    atomic(INTERFACES, cleaned, INTERFACES.stat().st_mode & 0o777)
    (STATE/f'lab{lab}.json').unlink()
    print('Removed only the empty owned MIRROR cable and its capture ownership record.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('prepare-switch', 'prepare-guac', 'install-guac', 'render-guac', 'install-control', 'check-guac', 'reconcile', 'remove'))
    parser.add_argument('--lab', type=int)
    parser.add_argument('--vmid', type=int)
    parser.add_argument('--snippet',type=Path)
    parser.add_argument('--adopt-test-guac', type=int,
                        help='Explicitly adopt the verified manual prototype; supply its GuacVM ID')
    args = parser.parse_args()
    if os.geteuid() != 0:
        parser.error('Run as root on the Proxmox node hosting both VMs')
    import fcntl
    # Service can read the journal while installation is in progress, but never
    # races a NIC/ownership update. Each command is safe to retry after failure.
    with open('/run/lock/cyberlab-capture-host.lock', 'a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if args.command == 'prepare-switch':
            prepare_switch(args.lab, args.vmid, args.adopt_test_guac)
        elif args.command == 'prepare-guac':
            prepare_guac(args.lab, args.vmid)
        elif args.command == 'install-guac':
            configure_guac(args.lab)
        elif args.command == 'render-guac':
            render_guac(args.lab,args.snippet)
        elif args.command == 'install-control':
            sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
            from SONIC.capture_provision import install
            install(args.lab)
        elif args.command == 'check-guac':
            check_guac(args.lab)
        elif args.command == 'remove':
            remove(args.lab)
        else:
            errors = []
            for path in STATE.glob('lab*.json'):
                try:
                    state=json.loads(path.read_text())
                    reconcile(state)
                    publish_inventory(state)
                except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as error:
                    errors.append(path.name+': '+str(error))
            if errors:
                raise RuntimeError('; '.join(errors))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, RuntimeError, OSError, KeyError, subprocess.SubprocessError) as error:
        print('Capture setup stopped: '+str(error), file=sys.stderr)
        sys.exit(1)

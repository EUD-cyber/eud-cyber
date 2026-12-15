"""Register the ready Android console through the existing GuacVM manifest."""
import copy
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

STATE = Path('/var/lib/cyberlab-android')


def profile(lab, *, state_root=STATE):
    base = json.loads(Path(__file__).with_name('connections.json').read_text(encoding='utf-8'))
    path = state_root/f'lab{lab}.json'
    if not path.exists():
        return base  # Existing sprint-1 Live ISO VMs have no managed console.
    from .console_proxy import validate, owned_vm, ENDPOINT, PORT
    state = validate(json.loads(path.read_text(encoding='utf-8')))
    if state['lab'] != lab or state.get('ready') is not True:
        return base
    owned_vm(state)
    result = copy.deepcopy(base)
    result['host'] = ENDPOINT
    result['connections'] = [dict(key='gui', protocol='vnc', port=PORT, password=state['vnc_password'])]
    return result


def update_manifest(path, lab, profile):
    path = Path(path)
    before = path.read_text(encoding='utf-8')
    data = json.loads(before)
    if data.get('version') != 1 or data.get('lab') != lab:
        raise ValueError('GuacVM manifest belongs to another lab/version')
    if not isinstance(data.get('components'), list) or not isinstance(data.get('profiles'), list):
        raise ValueError('Invalid GuacVM manifest')
    old = [p for p in data['profiles'] if p.get('component') == 'ANDROID01']
    if len(old) > 1:
        raise ValueError('Duplicate Android profiles')
    if old and old[0].get('connections'):
        if old[0] != profile:
            raise ValueError('Existing nonempty Android profile is protected; inspect it before replacement')
        return False
    data['profiles'] = [p for p in data['profiles'] if p.get('component') != 'ANDROID01']+[profile]
    if 'ANDROID01' not in data['components']:
        data['components'].append('ANDROID01')
    fd, temporary = tempfile.mkstemp(prefix='.android-manifest-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(data, stream); stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
        os.chmod(temporary, 0o600)
        if path.read_text(encoding='utf-8') != before:
            raise ValueError('GuacVM manifest changed during registration')
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary): os.unlink(temporary)
    return True


def register(lab, *, run=subprocess.run):
    selected = profile(lab)
    if not selected['connections']:
        raise ValueError('Android is not ready for automatic Guacamole registration')
    guests = json.loads(run(['pvesh','get','/cluster/resources','--type','vm','--output-format','json'],
                            check=True,capture_output=True,text=True,timeout=15).stdout)
    guacs = [g for g in guests if str(g.get('name','')).lower() == f'lab{lab}-guacvm']
    if not guacs:
        print('Android ready; the next fresh GuacVM installation discovers its managed VNC profile.', flush=True)
        return 'deferred'
    if len(guacs) != 1:
        raise ValueError('More than one GuacVM matches this lab')
    code = 'from pathlib import Path\nimport json,os,sys,tempfile\n'+inspect.getsource(update_manifest)
    code += '\npayload=json.load(sys.stdin)\nupdate_manifest("/opt/guacamole/data/installation-manifest.json",payload["lab"],payload["profile"])\n'
    response = run(['qm','guest','exec',str(guacs[0]['vmid']),'--pass-stdin','1','--','/usr/bin/python3','-c',code],
                   input=json.dumps(dict(lab=lab,profile=selected)),check=True,capture_output=True,text=True,timeout=60)
    status = json.loads(response.stdout)
    if not status.get('exited') or status.get('exitcode') != 0:
        raise ValueError('GuacVM registration failed; check its guest-agent and installation manifest')
    print('Android01 VNC profile registered; Connections reconciles it automatically.', flush=True)
    return 'registered'


if __name__ == '__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from ANDROID01.register_connection import register
    try:
        register(int(sys.argv[1]))
    except (ValueError,OSError,subprocess.SubprocessError) as error:
        print('Android registration stopped: '+str(error),file=sys.stderr);sys.exit(1)

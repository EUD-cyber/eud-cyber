"""Regenerate userdata for an installer-created GuacVM which has not booted yet."""
import argparse
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).parent))
import prepare_install


def command(*args):return subprocess.check_output(args,text=True,timeout=30).strip()


def repair(vmid,lab,run=command):
    if type(vmid) is not int or vmid<100 or type(lab) is not int or not 1<=lab<=16:raise ValueError('Invalid VMID/lab')
    if run('qm','status',str(vmid))!='status: stopped':raise ValueError('VM must be stopped; no snippet changed')
    config=dict(line.split(': ',1) for line in run('qm','config',str(vmid)).splitlines() if ': ' in line)
    if config.get('name')!=f'lab{lab}-guacvm':raise ValueError('VM name does not match the requested lab')
    custom=dict(item.split('=',1) for item in config.get('cicustom','').split(',') if '=' in item)
    volume=custom.get('user','')
    if not volume.endswith(f':snippets/GUACVM_userdata_lab{lab}.yaml'):raise ValueError('Not the expected installer snippet')
    path=Path(run('pvesm','path',volume))
    if not path.is_absolute() or path.is_symlink() or path.stat().st_size>8*1024*1024:raise ValueError('Unsafe snippet path/size')
    original=path.read_bytes();text=original.decode('utf-8')
    section=text.split('path: /opt/guacamole/data/installation-manifest.json',1)[1].split('\n  - path:',1)[0]
    match=re.search(r'^\s+content:\s*([A-Za-z0-9+/=]+)\s*$',section,re.M)
    if not match:raise ValueError('Missing prepared installation manifest; no changes made')
    manifest=json.loads(base64.b64decode(match[1],validate=True))
    if manifest.get('lab')!=lab:raise ValueError('Manifest lab mismatch')
    capture='path: /opt/cyberlab-capture/bootstrap.py' in text
    host=None
    if capture:
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CAPTURE'))
        import host
        state=host.load(lab)
        if state.get('guac_vmid')!=vmid:raise ValueError('Capture state belongs to another VM')
        host.capture_credentials(state)
    template=Path(__file__).with_name('GUACVM_userdata.yaml').read_text(encoding='utf-8')
    rendered=prepare_install.render(template,lab,manifest['components'],manifest.get('mrnobodyRole','standalone'))
    backup=path.with_name(path.name+'.before-download-repair')
    if not backup.exists():backup.write_bytes(original);backup.chmod(0o600)
    def atomic(data):
        fd,name=tempfile.mkstemp(prefix='.guac-repair-',dir=path.parent)
        try:
            with os.fdopen(fd,'wb') as stream:stream.write(data)
            os.chmod(name,0o600);os.replace(name,path)
        finally:
            if os.path.exists(name):os.unlink(name)
    try:
        atomic(rendered.encode())
        if capture:host.render_guac(lab,path)
        run('qm','cloudinit','update',str(vmid))
    except Exception:
        atomic(original);raise
    print(f'VM {vmid}: userdata regenerated ({path.stat().st_size} bytes), cloud-init updated. VM remains stopped.')
    print(f'Backup: {backup}')
    print(f'Next: qm start {vmid}. First boot will power off after successful installation; start it again afterwards.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vmid',type=int,required=True);parser.add_argument('--lab',type=int,required=True)
    args=parser.parse_args()
    try:repair(args.vmid,args.lab)
    except (ValueError,OSError,KeyError,IndexError,subprocess.SubprocessError) as error:raise SystemExit('GuacVM snippet repair stopped: '+str(error))

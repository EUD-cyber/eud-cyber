"""Render a fresh GUACVM cloud-init snippet with the exact lab VM selection.

Pure standard library; the Proxmox host does not need PyYAML. No VM commands or
secret-bearing manifest content are logged by this renderer.
"""
import argparse
import base64
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import sys
import re
import hashlib

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(Path(__file__).parent/'topology-api'))
from installer_menu import SINGLE_VMS as VMS, assignment
from install_catalog import connections as validate_manifest
TAGS=tuple(vm[0] for vm in VMS)
BASE=tuple(vm[0] for vm in VMS if vm[4])
CAPTURE_ASSETS=('runtime.py','image.json','nginx-location.conf','nginx-files.conf','control.py')


def bundle_assets(source):
    """Snapshot local assets, replacing mutable main downloads with write_files."""
    prefix='https://raw.githubusercontent.com/EUD-cyber/eud-cyber/main/INSTALLFILES/GUACVM/'
    pattern=re.compile(r'^  - wget -O (/opt/guacamole/[A-Za-z0-9_./-]+) '+re.escape(prefix)+r'([A-Za-z0-9_./-]+)[ \t]*$',re.M)
    files={};entries=[]
    for match in pattern.finditer(source):
        destination,name=match.groups()
        if '..' in Path(name).parts or destination!='/opt/guacamole/'+name:
            raise ValueError('Unsafe GuacVM asset mapping')
        asset=ROOT/'GUACVM'/name
        if not asset.is_file():raise ValueError('Missing local GuacVM asset: '+name)
        encoded=base64.b64encode(asset.read_bytes()).decode()
        files[name]=encoded
        entries.append('  - path: '+destination+'\n    owner: root:root\n    permissions: "0644"\n    encoding: b64\n    content: '+encoded+'\n')
    if not entries or source.count('\nruncmd:\n')!=1:
        raise ValueError('Expected fresh GuacVM user-data with local asset mappings')
    # Ship the complete local API package, including newly added dependencies
    # that an older template's individual download list did not know about.
    for asset in sorted((ROOT/'GUACVM/topology-api').glob('*.py')):
        name='topology-api/'+asset.name
        if name in files:continue
        encoded=base64.b64encode(asset.read_bytes()).decode();files[name]=encoded
        entries.append('  - path: /opt/guacamole/'+name+'\n    owner: root:root\n    permissions: "0644"\n    encoding: b64\n    content: '+encoded+'\n')
    for name in CAPTURE_ASSETS:
        files['capture/'+name]=base64.b64encode((ROOT/'GUACVM/capture'/name).read_bytes()).decode()
    snapshot=dict(version=1,files=files,sha256=hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest())
    marker='# CYBERLAB_GUAC_ASSETS '+base64.b64encode(json.dumps(snapshot,sort_keys=True).encode()).decode()+'\n'
    result=pattern.sub('',source)
    if prefix in result:raise ValueError('Unrecognized mutable GuacVM asset download')
    return result.replace('\nruncmd:\n','\n'+'\n'.join(entries)+'\n'+marker+'runcmd:\n',1)


def inventory_components(inventory,lab):
    found={'GUACVM'}
    for guest in inventory:
        name=str(guest.get('name','')).upper()
        for tag,_,_,script,_ in VMS:
            base=assignment((ROOT/script).read_text(encoding='utf-8'),'BASE_NAME').replace('${LAB}',str(lab)).upper()
            if name==base or name.startswith(base+'-'):
                if tag=='GUACVM': raise ValueError('A GUACVM already exists in this lab; no snippet or VM changed')
                found.add(tag);break
    return [t for t in TAGS if t in found]


def manifest(lab,components,role='standalone'):
    if type(lab) is not int or not 1<=lab<=16: raise ValueError('Lab must be 1..16')
    if not isinstance(components,list) or set(components)-set(TAGS): raise ValueError('Unknown component selection')
    if 'GUACVM' not in components: raise ValueError('GUACVM must be selected')
    if 'MRNOBODY' not in components: role='standalone'
    if role not in ('standalone','agent'): raise ValueError('Invalid MrNobody role')
    chosen=[t for t in TAGS if t in components]
    profiles=[]
    for vm in VMS:
        if vm[0] not in chosen: continue
        profile=json.loads((ROOT/Path(vm[3]).parent/'connections.json').read_text(encoding='utf-8'))
        if profile.get('component')!=vm[0]: raise ValueError('VM connection profile component mismatch')
        profiles.append(profile)
    result=dict(version=1,lab=lab,components=chosen,mrnobodyRole=role,profiles=profiles)
    validate_manifest(result)
    return result


def render(source,lab,components,role='standalone'):
    data=manifest(lab,components,role)
    if source.count('__GUACVM_INSTALL_MANIFEST_B64__')!=1: raise ValueError('Missing installation manifest placeholder')
    source=bundle_assets(source)
    return source.replace('__GUACVM_LAB_ID__',str(lab)).replace('__GUACVM_INSTALL_MANIFEST_B64__',
        base64.b64encode(json.dumps(data,sort_keys=True).encode()).decode())


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--lab',type=int,required=True)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    inventory=json.loads(subprocess.run(['pvesh','get','/cluster/resources','--type','vm','--output-format','json'],
        check=True,capture_output=True,text=True,timeout=15).stdout)
    if not isinstance(inventory,list) or any(not isinstance(g,dict) for g in inventory): raise ValueError('Invalid Proxmox inventory')
    discovered=inventory_components(inventory,args.lab)
    selected=os.environ.get('GUACVM_COMPONENTS')
    components=selected.split(',') if selected else discovered
    result=render(args.source.read_text(encoding='utf-8'),args.lab,components,os.environ.get('MRNOBODY_ROLE','standalone'))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    backup=args.output.with_name(args.output.name+'_bck')
    if args.output.exists() and not backup.exists():
        shutil.copy2(args.output,backup);os.chmod(backup,0o600)
    fd,name=tempfile.mkstemp(dir=args.output.parent,prefix='.guacvm-')
    try:
        with os.fdopen(fd,'w',encoding='utf-8',newline='\n') as f:
            f.write(result);f.flush();os.fsync(f.fileno())
        os.replace(name,args.output)
    finally:
        if os.path.exists(name): os.unlink(name)
    print('GUACVM manifest: lab '+str(args.lab)+'; selected '+', '.join(components))


if __name__=='__main__': main()

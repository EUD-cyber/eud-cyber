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

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(Path(__file__).parent/'topology-api'))
from installer_menu import SINGLE_VMS as VMS, assignment
from install_catalog import connections as validate_manifest
TAGS=tuple(vm[0] for vm in VMS)
BASE=tuple(vm[0] for vm in VMS if vm[4])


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

"""Install reviewed OT exercise files from one Git revision; never start containers."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
import time
import urllib.request

REPOSITORY='EUD-cyber/eud-cyber'
RAW='https://raw.githubusercontent.com/'+REPOSITORY+'/'
FOLDERS={'ot':('OT-PROCESS','OT-WATER-TANK','OT-COOLING','OT-OPENPLC'),
         'app':('OT-PROCESS','OT-HMI','OT-FUXA','OT-MQTT','OT-NODERED')}
CATALOG='INSTALLFILES/DOCKERFILES/OT-LAB/catalog.json'
LIMIT=1024*1024


def sha(data):return hashlib.sha256(data).hexdigest()


def relative(value):
    if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9_./-]+',value):raise ValueError('Invalid asset path')
    path=PurePosixPath(value)
    if path.is_absolute() or any(p in ('.','..') for p in value.split('/')):raise ValueError('Unsafe asset path')
    return value


def validate(plan):
    if not isinstance(plan,dict) or plan.get('version')!=1 or plan.get('role') not in FOLDERS or not re.fullmatch('[a-f0-9]{40}',plan.get('revision','')):
        raise ValueError('Expected a pinned OT asset plan')
    files=plan.get('files',[])
    if not isinstance(files,list) or not 1<=len(files)<=100:raise ValueError('Invalid asset count')
    seen=set()
    total=0
    for row in files:
        source=relative(row['source']);target=relative(row['target'])
        if not source.startswith('INSTALLFILES/DOCKERFILES/OT-') or target in seen:raise ValueError('Invalid asset mapping')
        if type(row['size']) is not int or not 0<=row['size']<=LIMIT or not re.fullmatch('[a-f0-9]{64}',row['sha256']):
            raise ValueError('Invalid asset size/checksum')
        seen.add(target)
        total+=row['size']
    if total>4*LIMIT:raise ValueError('Asset plan exceeds total download limit')
    return plan


def generate_catalog():
    base=Path(__file__).resolve().parent.parent
    rows=[]
    for folder in sorted(set(sum(FOLDERS.values(),()))):
        for file in sorted((base/folder).rglob('*'),key=lambda p:p.as_posix()):
            if not file.is_file() or file.suffix=='.pyc' or '__pycache__' in file.parts:continue
            if file.is_symlink():raise ValueError('Symlink in asset source')
            data=file.read_bytes();name=file.relative_to(base).as_posix()
            rows.append(dict(source='INSTALLFILES/DOCKERFILES/'+name,target=name,size=len(data),sha256=sha(data),
                             roles=[role for role,folders in FOLDERS.items() if folder in folders]))
    for name,target in [('README.md','EXERCISES.md'),('images.json','images.json')]:
        data=(base/'OT-LAB'/name).read_bytes()
        rows.append(dict(source='INSTALLFILES/DOCKERFILES/OT-LAB/'+name,target=target,size=len(data),sha256=sha(data),roles=['ot','app']))
    return dict(version=1,files=rows)


def local_plan(role,revision=None):
    root=Path(__file__).resolve().parents[3]
    if revision is None:
        revision=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True,timeout=10).strip()
    catalog=json.loads((root/CATALOG).read_text(encoding='utf-8'))
    plan=dict(version=1,role=role,revision=revision,files=[])
    for item in catalog['files']:
        if role not in item['roles']:continue
        row={key:item[key] for key in ('source','target','size','sha256')}
        data=(root/row['source']).read_bytes()
        if len(data)!=row['size'] or sha(data)!=row['sha256']:raise ValueError('OT catalog is stale: '+row['source'])
        plan['files'].append(row)
    return validate(plan)


def cloud_files(role):
    plan=local_plan(role)
    helper=Path(__file__).read_bytes()
    entries=[]
    for name,data in [('ot_assets.py',helper),('assets.json',json.dumps(plan).encode())]:
        entries.append('  - path: /usr/local/share/cyberlab-ot/'+name+'\n    owner: root:root\n    permissions: "0644"\n    encoding: b64\n    content: '+base64.b64encode(data).decode()+'\n')
    return '\n'.join(entries)


def get(url):
    last=None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url,timeout=20) as response:
                data=response.read(LIMIT+1)
            if len(data)>LIMIT:raise ValueError('Asset exceeds download limit')
            return data
        except (OSError,ValueError) as error:
            last=error
            if attempt<2:time.sleep(attempt+1)
    raise RuntimeError('OT asset download failed: '+url) from last


def target_path(root,name):
    path=root/relative(name)
    current=path
    while current!=root:
        if current.is_symlink():raise ValueError('Symlink in exercise destination')
        current=current.parent
    return path


def install(plan,destination=Path('/opt/ot-lab'),fetch=get):
    validate(plan)
    root=Path(destination).absolute()
    if any(p.is_symlink() for p in (root,*root.parents)):raise ValueError('Symlink in exercise destination')
    root.mkdir(parents=True,exist_ok=True)
    if (root/'.assets.lock').is_symlink():raise ValueError('Symlink asset lock')
    # One writer; no Docker or Compose command is executed by this downloader.
    import contextlib
    @contextlib.contextmanager
    def lock():
        if os.name=='nt':yield;return
        import fcntl
        with (root/'.assets.lock').open('a') as stream:
            fcntl.flock(stream,fcntl.LOCK_EX);yield
    with lock():
        receipt=root/'.assets.json'
        if receipt.is_symlink():raise ValueError('Symlink asset receipt')
        previous=json.loads(receipt.read_text()).get('files',{}) if receipt.exists() else {}
        needed=[]
        for row in plan['files']:
            path=target_path(root,row['target'])
            if path.exists():
                if not path.is_file():raise ValueError('Asset target is not a file: '+row['target'])
                digest=sha(path.read_bytes())
                if digest==row['sha256']:continue
                if previous.get(row['target'])!=digest:raise ValueError('Preserving edited/unowned file: '+str(path))
            needed.append(row)
        # Complete and validate all downloads before replacing installed files.
        with tempfile.TemporaryDirectory(prefix='.assets-stage-',dir=root) as directory:
            stage=Path(directory)
            for index,row in enumerate(needed):
                data=fetch(RAW+plan['revision']+'/'+row['source'])
                if len(data)!=row['size'] or sha(data)!=row['sha256']:raise ValueError('Asset checksum mismatch: '+row['target'])
                (stage/str(index)).write_bytes(data)
            for index,row in enumerate(needed):
                path=target_path(root,row['target']);path.parent.mkdir(parents=True,exist_ok=True)
                os.chmod(stage/str(index),0o644);os.replace(stage/str(index),path)
            result=dict(version=1,role=plan['role'],revision=plan['revision'],files={**previous,**{r['target']:r['sha256'] for r in plan['files']}})
            (stage/'receipt').write_text(json.dumps(result,indent=2)+'\n')
            os.replace(stage/'receipt',receipt)
        return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write-catalog',action='store_true')
    parser.add_argument('--plan',type=Path)
    parser.add_argument('--role',choices=tuple(FOLDERS))
    parser.add_argument('--ref',default='main')
    parser.add_argument('--destination',type=Path,default=Path('/opt/ot-lab'))
    args=parser.parse_args()
    if args.write_catalog:
        Path(__file__).with_name('catalog.json').write_text(json.dumps(generate_catalog(),indent=2)+'\n',encoding='utf-8')
        return
    if args.plan:
        plan=json.loads(args.plan.read_text())
    else:
        if args.role is None:parser.error('Use --plan or --role')
        if not re.fullmatch(r'[A-Za-z0-9_.-]+',args.ref):parser.error('Use a commit SHA, tag or simple branch name')
        revision=args.ref if re.fullmatch('[a-f0-9]{40}',args.ref) else json.loads(get('https://api.github.com/repos/'+REPOSITORY+'/commits/'+args.ref))['sha']
        catalog=json.loads(get(RAW+revision+'/'+CATALOG))
        plan=dict(version=catalog['version'],role=args.role,revision=revision,
            files=[{k:v for k,v in row.items() if k!='roles'} for row in catalog['files'] if args.role in row['roles']])
    result=install(plan,args.destination)
    print('OT exercise files ready: '+result['role']+' at '+result['revision']+'. No containers started.')


if __name__=='__main__':
    try:main()
    except (ValueError,RuntimeError,OSError) as error:raise SystemExit(str(error))

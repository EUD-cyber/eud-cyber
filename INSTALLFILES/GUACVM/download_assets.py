"""Download one reviewed GuacVM asset revision before any service is started."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import tempfile
import time
import urllib.request

RAW='https://raw.githubusercontent.com/EUD-cyber/eud-cyber/'
PREFIX='INSTALLFILES/GUACVM/'
MAX_FILE=2*1024*1024
MAX_TOTAL=8*1024*1024
SYSTEM_TARGETS={'/etc/tmpfiles.d/cyberlab-nat.conf','/etc/systemd/system/guac-nat.service','/etc/systemd/system/guac-nat-api.service'}
PRIVATE_TARGETS={'/opt/guacamole/postgres-password','/opt/guacamole/data/installation-manifest.json'}


def sha(data):return hashlib.sha256(data).hexdigest()


def validate(plan):
    if not isinstance(plan,dict) or plan.get('version')!=2 or not re.fullmatch('[a-f0-9]{40}',plan.get('revision','')):
        raise ValueError('Expected a pinned GuacVM asset plan')
    if type(plan.get('lab')) is not int or not 1<=plan['lab']<=16:raise ValueError('Invalid lab')
    files=plan.get('files')
    if not isinstance(files,dict) or not 1<=len(files)<=150:raise ValueError('Invalid asset count')
    seen=set();total=0
    for name,row in files.items():
        if not isinstance(name,str) or not re.fullmatch('[A-Za-z0-9_./-]+',name) or any(p in ('.','..','') for p in name.split('/')):
            raise ValueError('Unsafe asset name')
        target=row['target'];path=PurePosixPath(target)
        if (not re.fullmatch('/[A-Za-z0-9_./-]+',target) or not path.is_absolute() or any(p in ('.','..','') for p in target[1:].split('/'))
                or not (target.startswith('/opt/guacamole/') or target in SYSTEM_TARGETS)
                or target in PRIVATE_TARGETS or target in seen):raise ValueError('Unsafe or duplicate asset target')
        if row.get('mode') not in ('0644','0755'):raise ValueError('Invalid asset mode')
        if type(row.get('size')) is not int or not 0<=row['size']<=MAX_FILE:raise ValueError('Invalid asset size')
        if not re.fullmatch('[a-f0-9]{64}',row.get('sha256','')):raise ValueError('Invalid asset checksum')
        seen.add(target);total+=row['size']
    if total>MAX_TOTAL:raise ValueError('Asset plan exceeds download budget')
    if plan.get('sha256')!=sha(json.dumps(files,sort_keys=True).encode()):raise ValueError('Invalid asset plan digest')
    return plan


def fetch(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url,timeout=20) as response:data=response.read(MAX_FILE+1)
            if len(data)>MAX_FILE:raise ValueError('Downloaded asset is too large')
            return data
        except OSError:
            if attempt==3:raise
            time.sleep(2**attempt)


def destination(root,target):
    root=Path(root).absolute();path=root/target.lstrip('/')
    if any(p.is_symlink() for p in (path,*path.parents)):raise ValueError('Symlink in asset destination')
    return path


def install(plan,root=Path('/'),get=fetch):
    validate(plan)
    # Verify all dependencies before replacing any installed file.
    with tempfile.TemporaryDirectory(prefix='cyberlab-guac-assets-') as directory:
        stage=Path(directory);rows=list(plan['files'].items())
        def download(item):
            name,row=item;data=get(RAW+plan['revision']+'/'+PREFIX+name)
            if len(data)!=row['size'] or sha(data)!=row['sha256']:raise ValueError('Checksum mismatch: '+name)
            destination(root,row['target'])
            path=stage/name;path.parent.mkdir(parents=True,exist_ok=True)
            if name=='bootstrap/docker-compose.yml':
                if data.count(b'__GUACVM_LAB_ID__')!=1:raise ValueError('Missing Compose lab placeholder')
                data=data.replace(b'__GUACVM_LAB_ID__',str(plan['lab']).encode())
            path.write_bytes(data)
            return name
        with ThreadPoolExecutor(max_workers=4) as pool:
            for count,future in enumerate(as_completed([pool.submit(download,item) for item in rows]),1):
                name=future.result();print('GuacVM assets: '+str(count)+'/'+str(len(rows))+' verified '+name,flush=True)
        for name,row in rows:
            target=destination(root,row['target']);target.parent.mkdir(parents=True,exist_ok=True)
            # Atomic per-file publication, including across /tmp and /opt filesystems.
            fd,temporary=tempfile.mkstemp(prefix='.guac-asset-',dir=target.parent)
            try:
                with os.fdopen(fd,'wb') as stream:stream.write((stage/name).read_bytes())
                os.chmod(temporary,int(row['mode'],8));os.replace(temporary,target)
            finally:
                if os.path.exists(temporary):os.unlink(temporary)
    print('GuacVM assets ready: '+plan['revision']+'; lab '+str(plan['lab']),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('plan',type=Path)
    try:install(json.loads(parser.parse_args().plan.read_text()))
    except (OSError,ValueError,KeyError) as error:raise SystemExit('GuacVM asset download failed: '+str(error))

"""Render fresh AppSrv userdata with a pinned, verified IT-side OT asset plan."""
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'DOCKERFILES/OT-LAB'))
import ot_assets


def render(output):
    source=Path(__file__).with_name('APPSRV01_userdata.yaml').read_text(encoding='utf-8')
    if source.count('__OT_ASSETS_WRITE_FILES__')!=1:raise ValueError('Missing AppSrv OT asset placeholder')
    source=source.replace('# __OT_ASSETS_WRITE_FILES__',ot_assets.cloud_files('app'))
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix='.appsrv01-',dir=output.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8',newline='\n') as stream:stream.write(source)
        os.chmod(name,0o600);os.replace(name,output)
    finally:
        if os.path.exists(name):os.unlink(name)


if __name__=='__main__':render(sys.argv[1])

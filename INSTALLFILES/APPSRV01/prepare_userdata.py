"""Render AppSrv userdata with verified OT assets and an optional file-role tool."""
import base64
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'DOCKERFILES/OT-LAB'))
import ot_assets


def render(output):
    source=Path(__file__).with_name('APPSRV01_userdata.yaml').read_text(encoding='utf-8')
    if source.count('__OT_ASSETS_WRITE_FILES__')!=1:raise ValueError('Missing AppSrv OT asset placeholder')
    helper = Path(__file__).with_name('cyberlab-files').read_bytes()
    files = ot_assets.cloud_files('app') + (
        '\n  - path: /usr/local/sbin/cyberlab-files\n'
        '    owner: root:root\n'
        '    permissions: "0755"\n'
        '    encoding: b64\n'
        '    content: ' + base64.b64encode(helper).decode('ascii') + '\n'
    )
    source=source.replace('# __OT_ASSETS_WRITE_FILES__',files)
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix='.appsrv01-',dir=output.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8',newline='\n') as stream:stream.write(source)
        os.chmod(name,0o600);os.replace(name,output)
    finally:
        if os.path.exists(name):os.unlink(name)


if __name__=='__main__':render(sys.argv[1])

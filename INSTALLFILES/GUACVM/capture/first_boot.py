"""Install capture from verified local assets; state and SSH keys are per lab."""
import json
import os
import subprocess
from pathlib import Path


def payload(config,ssh,files=None):
    root=Path('/opt/guacamole')
    def content(name):
        return files[name] if files is not None else (root/name).read_text(encoding='utf-8')
    api_names=[name.removeprefix('topology-api/') for name in files if name.startswith('topology-api/') and name.endswith('.py')] if files is not None else [p.name for p in (root/'topology-api').glob('*.py')]
    return dict(config=config,ssh=ssh,
        runtime=content('capture/runtime.py'),image=content('capture/image.json'),
        nginx=content('capture/nginx-location.conf'),nginx_files=content('capture/nginx-files.conf'),
        control=content('capture/control.py'),nat_manager=content('scripts/nat_manager.py'),
        api={name:content('topology-api/'+name) for name in api_names},
        web={name:content('nginx/web/'+name) for name in ('capture-nav.js','capture.js','capture-files.js','capture.css','pages/capture.html')})


def install(config,ssh,files=None):
    p=payload(config,ssh,files)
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
        nginx.write_text(text.replace('    # Cyberlab static frontend',p['nginx']+'\n    # Cyberlab static frontend',1))
    for name,key in [('runtime.py','runtime'),('image.json','image')]:
        target=root/name;target.write_text(p[key]);target.chmod(0o600)
    text=nginx.read_text()
    if p['nginx_files'] not in text:
        if 'location ^~ /api/capture/files' in text or '# Cyberlab static frontend' not in text:
            raise RuntimeError('Existing nginx upload configuration needs review')
        nginx.write_text(text.replace('    # Cyberlab static frontend',p['nginx_files']+'\n    # Cyberlab static frontend',1))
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

"""Provision a forced-command key and pin the SONiC host key over trusted serial."""
import base64
import json
import re
from pathlib import Path
import sys

from CAPTURE import host


def install(lab):
    state=host.load(lab)
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'SONIC'))
    from serial_bootstrap import Console
    keys=host.STATE/'keys';keys.mkdir(mode=0o700,parents=True,exist_ok=True)
    key=keys/f'lab{lab}_ed25519'
    if not key.exists():
        host.run('ssh-keygen','-q','-t','ed25519','-N','','-f',key,'-C',f'cyberlab-capture-lab{lab}')
    key.chmod(0o600)
    public=host.run('ssh-keygen','-y','-f',key).stdout.strip()
    config=host.check_vm(state)
    ports={f'Ethernet{4*(n-1)}':dict(interface=f'eth{n}',mac=host.mac(config[f'net{n}'])) for n in range(1,21)}
    if host.mac(config['net21'])!=state['switch_mac']:
        raise ValueError('MIRROR MAC changed before control provisioning')
    mapping=dict(version=1,lab=lab,ports=ports,destination=dict(interface='eth21',mac=state['switch_mac']))
    source=Path(__file__).resolve().parents[1]/'SONIC/capture_control.py'
    payload=base64.b64encode(json.dumps(dict(source=source.read_text(),mapping=mapping,public=public,lab=lab)).encode()).decode()
    deployment='''import base64,json,os,pwd,subprocess
from pathlib import Path
p=json.loads(base64.b64decode('%s'))
root=Path('/usr/local/lib/cyberlab');root.mkdir(parents=True,exist_ok=True);root.chmod(0o755)
script=root/'capture_control.py';script.write_text(p['source']);script.chmod(0o755)
cfg=Path('/etc/cyberlab-capture-switch.json');cfg.write_text(json.dumps(p['mapping']));cfg.chmod(0o600)
rule=Path('/etc/sudoers.d/cyberlab-capture')
rule.write_text('admin ALL=(root) NOPASSWD: /usr/bin/python3 /usr/local/lib/cyberlab/capture_control.py\\n');rule.chmod(0o440)
subprocess.run(['visudo','-cf',str(rule)],check=True,stdout=subprocess.DEVNULL)
user=pwd.getpwnam('admin');directory=Path(user.pw_dir)/'.ssh';directory.mkdir(exist_ok=True,mode=0o700)
directory.chmod(0o700);os.chown(directory,user.pw_uid,user.pw_gid)
target=directory/'authorized_keys';lines=target.read_text().splitlines() if target.exists() else []
tag='cyberlab-capture-lab'+str(p['lab'])
lines=[line for line in lines if not line.endswith(' '+tag)]
lines.append('restrict,command="sudo -n /usr/bin/python3 /usr/local/lib/cyberlab/capture_control.py" '+p['public']+' '+tag)
target.write_text('\\n'.join(lines)+'\\n');target.chmod(0o600);os.chown(target,user.pw_uid,user.pw_gid)
print('CYBERLAB_CAPTURE_HOSTKEY:'+Path('/etc/ssh/ssh_host_ed25519_key.pub').read_text().strip())
''' % payload
    encoded=base64.b64encode(deployment.encode()).decode()
    print('Installing restricted switch capture control through serial; close other serial consoles.',flush=True)
    console=Console(Path('/run/qemu-server')/f'{state["switch_vmid"]}.serial0')
    try:
        console.send('')
        _,match=console.expect(rb'(login:\s*$|admin@[^\r\n]*[\$#] |(?:root@[^\r\n]*|bash[^\r\n]*)# )\s*$',120)
        if match[1].lstrip().startswith(b'login:'):
            console.send('admin');console.expect(rb'[Pp]assword:\s*$');console.send('YourPaSsWoRd')
            console.expect(rb'admin@[^\r\n]*[\$#] ')
        console.send("sudo -S -p 'CYBERLAB_SUDO:' /bin/bash --noprofile --norc")
        _,match=console.expect(rb'(CYBERLAB_SUDO:|(?:root@[^\r\n]*|bash[^\r\n]*)# )\s*$',30)
        if match[1]==b'CYBERLAB_SUDO:':
            console.send('YourPaSsWoRd');console.expect(rb'(?:root@[^\r\n]*|bash[^\r\n]*)# ')
        console.run('umask 077; mkdir -p /var/lib/cyberlab; : > /var/lib/cyberlab/capture-deploy.b64')
        for offset in range(0,len(encoded),768):
            console.run("printf '%s' '"+encoded[offset:offset+768]+"' >> /var/lib/cyberlab/capture-deploy.b64")
        console.run('base64 -d /var/lib/cyberlab/capture-deploy.b64 > /var/lib/cyberlab/capture-deploy.py')
        output=console.run('python3 /var/lib/cyberlab/capture-deploy.py',60)
        match=re.search(rb'CYBERLAB_CAPTURE_HOSTKEY:(ssh-ed25519 [A-Za-z0-9+/=]+)',output)
        if not match: raise RuntimeError('No verified switch host key returned through serial')
        address=json.loads((host.SWITCH_STATE/(state['name']+'.json')).read_text())['management_address']
        known=keys/f'lab{lab}_known_hosts'
        host.atomic(known,address+' '+match[1].decode()+'\n')
        state['switch_address']=address;state['control_ready']=True
        host.save(state)
    finally: console.close()


def credentials(lab):
    state=host.load(lab)
    if state.get('control_ready') is not True:
        install(lab);state=host.load(lab)
    keys=host.STATE/'keys'
    return state,dict(private_key=(keys/f'lab{lab}_ed25519').read_text(),
                      known_hosts=(keys/f'lab{lab}_known_hosts').read_text())

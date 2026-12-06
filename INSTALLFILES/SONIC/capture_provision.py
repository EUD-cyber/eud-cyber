"""Provision a forced-command key and pin the SONiC host key over trusted serial."""
import base64
import json
import re
from pathlib import Path
import sys
import inspect
import subprocess

from CAPTURE import host


def host_keys():
    """Export only public keys derived from existing, configured sshd host keys."""
    settings=subprocess.run(['/usr/sbin/sshd','-T'],check=True,capture_output=True,text=True,timeout=15).stdout
    result=[]
    for line in settings.splitlines():
        field,_,value=line.partition(' ')
        if field!='hostkey' or not Path(value.strip()).is_file(): continue
        key=subprocess.run(['ssh-keygen','-y','-P','','-f',value.strip()],
                           capture_output=True,text=True,timeout=15)
        if key.returncode: continue
        parts=key.stdout.split()
        if len(parts)<2 or parts[0] not in ('ssh-ed25519','ssh-rsa','ecdsa-sha2-nistp256','ecdsa-sha2-nistp384','ecdsa-sha2-nistp521'): continue
        public=' '.join(parts[:2])
        if not re.fullmatch(r'[A-Za-z0-9+/]+={0,2}',parts[1]): continue
        if public not in result: result.append(public)
    if not result: raise RuntimeError('No supported SSH host key found in the effective sshd configuration')
    return result


def verified_host_keys(output):
    keys=[]
    for match in re.finditer(rb'^CYBERLAB_CAPTURE_HOSTKEY:((?:ssh-ed25519|ssh-rsa|ecdsa-sha2-nistp(?:256|384|521)) [A-Za-z0-9+/]+={0,2})\r?$',output,re.M):
        public=match[1].decode('ascii')
        if public not in keys: keys.append(public)
    if not keys: raise RuntimeError('No verified switch host key returned through serial')
    return keys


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
    deployment=inspect.getsource(host_keys)+'\n'+'''import base64,json,os,pwd,subprocess,re
from pathlib import Path
p=json.loads(base64.b64decode('%s'))
known_keys=host_keys()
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
for public_hostkey in known_keys: print('CYBERLAB_CAPTURE_HOSTKEY:'+public_hostkey)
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
        console.run('test "$(id -u)" = 0',label='capture administrator access check')
        console.run('umask 077; mkdir -p /var/lib/cyberlab; : > /var/lib/cyberlab/capture-deploy.b64',label='capture directory preparation')
        for offset in range(0,len(encoded),768):
            console.run("printf '%s' '"+encoded[offset:offset+768]+"' >> /var/lib/cyberlab/capture-deploy.b64",label='capture script transfer')
        console.run('base64 -d /var/lib/cyberlab/capture-deploy.b64 > /var/lib/cyberlab/capture-deploy.py',label='capture script decoding')
        # A separate log avoids pointing capture failures at the VLAN bootstrap
        # log. Export only a bounded diagnostic marker through the serial layer.
        wrapper="import runpy;\ntry: runpy.run_path('/var/lib/cyberlab/capture-deploy.py',run_name='__main__')\nexcept Exception as error:\n print('CYBERLAB_SONIC_ERROR: '+type(error).__name__+': '+str(error)[:500]);raise"
        import shlex
        output=console.run('python3 -c '+shlex.quote(wrapper)+' > /var/lib/cyberlab/capture-deploy.log 2>&1; status=$?; tail -n 25 /var/lib/cyberlab/capture-deploy.log; (exit "$status")',60,label='capture helper and configured SSH host keys')
        public_keys=verified_host_keys(output)
        address=json.loads((host.SWITCH_STATE/(state['name']+'.json')).read_text())['management_address']
        known=keys/f'lab{lab}_known_hosts'
        host.atomic(known,''.join(address+' '+public+'\n' for public in public_keys))
        state['switch_address']=address;state['control_ready']=True
        host.save(state)
    finally: console.close()


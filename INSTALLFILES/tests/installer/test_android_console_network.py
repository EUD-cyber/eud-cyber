"""Real OVS/network-namespace console isolation with a bounded fake qm backend."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from ANDROID01 import console_proxy as proxy


@unittest.skipUnless(sys.platform=='linux' and hasattr(os,'geteuid') and os.geteuid()==0,
                     'Isolated Linux root networking test')
class ConsoleNetworkTests(unittest.TestCase):
    def setUp(self):
        if shutil.which('qm') or not shutil.which('ovs-vsctl'):
            self.skipTest('Requires a disposable Linux host without Proxmox and with OVS')
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.processes=[];self.created=[]
        self.addCleanup(self.cleanup_network)
        self.states=[]
        for lab in (15,16):
            item=proxy.identity(lab)
            existing=subprocess.run(['ovs-vsctl','br-exists',item['bridge']],capture_output=True)
            if existing.returncode==0:
                self.skipTest('Refusing to touch an existing lab bridge')
            namespaces=subprocess.check_output(['ip','netns','list'],text=True)
            if item['namespace'] in namespaces or f'android-guac-test-{lab}' in namespaces:
                self.skipTest('Refusing to touch an existing namespace')
        fake=self.root/'qm'
        fake.write_text('''#!/usr/bin/python3
import os,sys
vmid=int(sys.argv[2]);lab=vmid//1000
if sys.argv[1]=='config':
 print(f'name: lab{lab}-android01')
 print(f'smbios1: uuid=00000000-0000-0000-0000-{lab:012d}')
 print(f'net1: virtio,bridge=lab{lab}_oobm')
elif sys.argv[1]=='vncproxy':
 assert os.environ.get('LC_PVE_TICKET')=='TestOnly'
 os.write(1,b'RFB 003.008\\n'+str(vmid).encode())
else:raise SystemExit(1)
''',encoding='utf-8');fake.chmod(0o755)
        self.environment=patch.dict(os.environ,PATH=str(self.root)+':'+os.environ['PATH'])
        self.environment.start();self.addCleanup(self.environment.stop)
        for lab in (15,16):
            item=proxy.identity(lab)
            self.run_cmd(['ovs-vsctl','add-br',item['bridge']]);self.created.append(lab)
            record=dict(owner=proxy.OWNER,lab=lab,vmid=lab*1000+12,
                        vm_uuid=f'00000000-0000-0000-0000-{lab:012d}',vnc_password='TestOnly',ready=True)
            file=self.root/f'lab{lab}.json';proxy.atomic(file,record)
            proxy.prepare(record)
            proxy.prepare(record)  # Owned preparation must be idempotent.
            client=f'android-guac-test-{lab}'
            self.run_cmd(['ip','netns','add',client])
            self.run_cmd(['ip','netns','exec',client,'ip','link','set','lo','up'])
            self.run_cmd(['ip','link','add',f'AG{lab}_TEST','type','veth','peer','name','eth0','netns',client])
            self.run_cmd(['ovs-vsctl','add-port',item['bridge'],f'AG{lab}_TEST'])
            self.run_cmd(['ip','link','set',f'AG{lab}_TEST','up'])
            self.run_cmd(['ip','netns','exec',client,'ip','link','set','eth0','up'])
            self.run_cmd(['ip','netns','exec',client,'ip','address','add','172.20.0.1/24','dev','eth0'])
            process=subprocess.Popen(['ip','netns','exec',item['namespace'],sys.executable,
                                      str(ROOT/'ANDROID01/console_proxy.py'),'serve','--state',str(file)],
                                     stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
            self.processes.append(process);self.states.append(record)
        time.sleep(0.5)
        for process in self.processes:
            if process.poll() is not None:
                self.fail('Console relay did not start: '+process.stderr.read().decode())

    @staticmethod
    def run_cmd(args):
        try:
            return subprocess.run(args,check=True,capture_output=True,text=True,timeout=15).stdout.strip()
        except subprocess.CalledProcessError as error:
            raise RuntimeError('Isolated test command failed: '+error.stderr) from error

    def cleanup_network(self):
        for process in self.processes:
            process.terminate()
            try:process.wait(timeout=5)
            except subprocess.TimeoutExpired:process.kill();process.wait(timeout=5)
            if process.stderr:process.stderr.close()
        for lab in reversed(self.created):
            item=proxy.identity(lab)
            subprocess.run(['ip','netns','delete',f'android-guac-test-{lab}'],capture_output=True)
            subprocess.run(['ip','netns','delete',item['namespace']],capture_output=True)
            subprocess.run(['ovs-vsctl','--if-exists','del-br',item['bridge']],capture_output=True)

    def connect(self,lab,source='172.20.0.1'):
        script=('import socket; s=socket.socket(); s.settimeout(4); '
                f's.bind(("{source}",0)); s.connect(("172.20.0.240",5900)); '
                'data=b""\nwhile True:\n block=s.recv(1024)\n if not block:break\n data+=block\n'
                'print(data.decode())')
        return self.run_cmd(['ip','netns','exec',f'android-guac-test-{lab}',sys.executable,'-c',script])

    def test_same_ips_reach_only_their_own_lab_vm_and_rogue_sources_are_rejected(self):
        self.assertEqual(self.connect(15),'RFB 003.008\n15012')
        self.assertEqual(self.connect(16),'RFB 003.008\n16012')
        # A host restart loses runtime namespaces/veths but retains OVS records.
        original=self.processes[0]
        original.terminate();original.wait(timeout=5)
        if original.stderr:original.stderr.close()
        self.run_cmd(['ip','netns','delete',proxy.identity(15)['namespace']])
        proxy.prepare(self.states[0])
        restarted=subprocess.Popen(original.args,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        self.processes[0]=restarted
        deadline=time.monotonic()+10
        while time.monotonic()<deadline:
            if restarted.poll() is not None:
                self.fail('Restarted relay failed: '+restarted.stderr.read().decode())
            listening=self.run_cmd(['ip','netns','exec',proxy.identity(15)['namespace'],'ss','-ltn'])
            if '172.20.0.240:5900' in listening:
                break
            time.sleep(0.1)
        else:self.fail('Restarted relay did not begin listening')
        self.assertEqual(self.connect(15),'RFB 003.008\n15012')
        self.run_cmd(['ip','netns','exec','android-guac-test-15','ip','address','add','172.20.0.99/24','dev','eth0'])
        self.assertEqual(self.connect(15,source='172.20.0.99'),'')
        for record in self.states:
            namespace=proxy.identity(record['lab'])['namespace']
            routes=json.loads(self.run_cmd(['ip','netns','exec',namespace,'ip','-j','route','show','default']))
            self.assertEqual(routes,[])
            forwarding=self.run_cmd(['ip','netns','exec',namespace,'sysctl','-n','net.ipv4.ip_forward'])
            self.assertEqual(forwarding,'0')


if __name__=='__main__':unittest.main()

"""Real HTTP/TLS DNAT+SNAT in three disposable Linux network namespaces.

Run with sudo on a disposable Linux CI host. Never modifies its host firewall.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

ROOT=Path(__file__).resolve().parents[2]/'GUACVM'
sys.path.insert(0,str(ROOT/'topology-api'))
import nat_client


def run(args,check=True,**kwargs):
    return subprocess.run(args,capture_output=True,text=True,check=check,timeout=20,**kwargs)


class NatNetworkTests(unittest.TestCase):
    def test_real_http_https_edit_remove_restart_and_conflict(self):
        if os.geteuid()!=0: self.fail('Run network namespace acceptance with sudo')
        tag=str(os.getpid())
        vm,client,target=['guac-nat-'+name+'-'+tag for name in ('vm','client','target')]
        spaces=[vm,client,target]; processes=[]
        with tempfile.TemporaryDirectory(prefix='guac-nat-network-') as tmp:
            env=dict(os.environ,CYBERLAB_NAT_STATE=tmp+'/rules.json',CYBERLAB_NAT_SOCKET=tmp+'/manager.sock')
            os.environ['GUACVM_NAT_SOCKET']=tmp+'/manager.sock'
            try:
                for name in spaces:
                    run(['ip','netns','add',name]);run(['ip','-n',name,'link','set','lo','up'])
                for label,peer,vmif,left,right in [('e',client,'eth0','10.77.1.1/24','10.77.1.2/24'),('l',target,'eth1','172.20.0.1/24','172.20.0.99/24')]:
                    a,b='gn'+label+'a'+tag,'gn'+label+'b'+tag
                    run(['ip','link','add',a,'type','veth','peer','name',b])
                    run(['ip','link','set',a,'netns',vm]);run(['ip','link','set',b,'netns',peer])
                    run(['ip','-n',vm,'link','set',a,'name',vmif]);run(['ip','-n',peer,'link','set',b,'name','eth0'])
                    for ns,iface,addr in [(vm,vmif,left),(peer,'eth0',right)]:
                        run(['ip','-n',ns,'addr','add',addr,'dev',iface]);run(['ip','-n',ns,'link','set',iface,'up'])
                for port in [8081,8082]:
                    directory=Path(tmp)/str(port);directory.mkdir();(directory/'index.html').write_text('destination-'+str(port))
                    processes.append(subprocess.Popen(['ip','netns','exec',target,sys.executable,'-m','http.server',str(port),'--bind','172.20.0.99','--directory',str(directory)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
                cert,key=tmp+'/cert.pem',tmp+'/key.pem'
                run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=nat-fixture','-keyout',key,'-out',cert])
                tls="import http.server,ssl,sys,functools;s=http.server.HTTPServer(('172.20.0.99',8443),functools.partial(http.server.SimpleHTTPRequestHandler,directory=sys.argv[3]));c=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);c.load_cert_chain(sys.argv[1],sys.argv[2]);s.socket=c.wrap_socket(s.socket,server_side=True);s.serve_forever()"
                processes.append(subprocess.Popen(['ip','netns','exec',target,sys.executable,'-c',tls,cert,key,tmp+'/8081'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
                processes.append(subprocess.Popen(['ip','netns','exec',vm,sys.executable,str(ROOT/'scripts/nat_manager.py'),'serve'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
                for _ in range(100):
                    if Path(tmp+'/manager.sock').exists(): break
                    time.sleep(.05)
                time.sleep(.3)
                rules=[dict(key='http',externalPort=3100,host='172.20.0.99',port=8081),dict(key='https',externalPort=3101,host='172.20.0.99',port=8443)]
                self.assertEqual(len(nat_client.call('validate',rules)),2)
                nat_client.call('apply',rules)
                def curl(protocol,port,check=True):
                    return run(['ip','netns','exec',client,'curl','--noproxy','*','--fail','--silent','--show-error','--insecure','--max-time','3',f'{protocol}://10.77.1.1:{port}/'],check=check)
                self.assertIn('destination-8081',curl('http',3100).stdout)
                self.assertIn('destination-8081',curl('https',3101).stdout)
                run(['ip','netns','exec',vm,'iptables','-t','nat','-N','FOREIGN_TEST'])
                run(['ip','netns','exec',vm,'iptables','-t','nat','-A','FOREIGN_TEST','-p','tcp','--dport','3200','-j','DNAT','--to-destination','172.20.0.99:8081'])
                with self.assertRaises(nat_client.NatError): nat_client.call('validate',[dict(rules[0],externalPort=3200)])
                # Real host listener + foreign DNAT + DB-proposed port must all
                # be skipped by the allocator, without guessing the target port.
                processes.append(subprocess.Popen(['ip','netns','exec',vm,sys.executable,'-m','http.server','3000','--bind','10.77.1.1'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
                for _ in range(50):
                    if ':3000 ' in run(['ip','netns','exec',vm,'ss','-H','-ltn']).stdout: break
                    time.sleep(.05)
                run(['ip','netns','exec',vm,'iptables','-t','nat','-A','FOREIGN_TEST','-p','tcp','--dport','3001','-j','DNAT','--to-destination','172.20.0.99:8081'])
                allocated=nat_client.call('allocate',rules+[dict(key='pending-db',externalPort=3002,host='172.20.0.99',port=8081),dict(key='auto',externalPort=None,host='172.20.0.99',port=8082)])
                auto=next(r for r in allocated if r['key']=='auto')
                self.assertEqual((auto['externalPort'],auto['port']),(3003,8082))
                nat_client.call('apply',allocated)
                self.assertIn('destination-8082',curl('http',auto['externalPort']).stdout)
                rules[0]['port']=8082;nat_client.call('apply',rules)
                self.assertIn('destination-8082',curl('http',3100).stdout)
                # Repeated apply remains idempotent and preserves unrelated chains.
                nat_client.call('apply',rules)
                foreign=run(['ip','netns','exec',vm,'iptables-save','-t','nat']).stdout
                self.assertIn('FOREIGN_TEST',foreign)
                self.assertIn('--dport 3200',foreign)
                nat_client.call('apply',rules[1:])
                self.assertNotEqual(curl('http',3100,False).returncode,0)
                self.assertIn('destination-8081',curl('https',3101).stdout)
                run(['ip','netns','exec',vm,'bash',str(ROOT/'nat.sh'),'remove'],env=env)
                self.assertNotEqual(curl('https',3101,False).returncode,0)
                run(['ip','netns','exec',vm,'bash',str(ROOT/'nat.sh'),'apply'],env=env)
                self.assertIn('destination-8081',curl('https',3101).stdout)
                self.assertEqual(json.loads(Path(tmp+'/rules.json').read_text()),rules[1:])
                self.assertEqual(oct(Path(tmp+'/manager.sock').stat().st_mode & 0o777),'0o600')
                print('Real HTTP/TLS forwarding, edit, deletion, restart, foreign conflict and chain preservation passed.')
            finally:
                for process in processes:
                    process.terminate()
                    try: process.wait(timeout=3)
                    except subprocess.TimeoutExpired: process.kill();process.wait()
                for name in reversed(spaces): run(['ip','netns','delete',name],check=False)


if __name__=='__main__': unittest.main(verbosity=2)

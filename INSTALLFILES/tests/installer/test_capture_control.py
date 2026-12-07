"""Mirror state transitions, protected TC rules, pinned SSH and first-boot delivery."""
import base64
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import os
import unittest
from unittest.mock import patch

from test_capture import module,ROOT,state,host,guest,docker_item
switch=module('switch_capture','SONIC/capture_control.py')
broker=module('capture_broker','GUACVM/capture/control.py')
sys.path.insert(0,str(ROOT))
provision=module('capture_provision','SONIC/capture_provision.py')


def manifest():
    ports={p:dict(interface=f'eth{n}',mac=f'02:00:00:00:00:{n:02x}') for n,p in enumerate(switch.PORTS,1)}
    return dict(version=1,lab=1,ports=ports,destination=dict(interface='eth21',mac='02:00:00:00:00:15'))


class Kernel:
    def __init__(self):
        self.rows={};self.qdiscs=set();self.fail_once=False;self.calls=[]
    def run(self,*args):
        self.calls.append(args)
        if args[:2]==('ip','-j'):
            return json.dumps([dict(ifname=f'eth{n}',address=f'02:00:00:00:00:{n:02x}',operstate='UP') for n in range(1,22)])
        if args[0]=='sonic-cfggen':
            return json.dumps(dict(DEVICE_METADATA={'localhost':{'hwsku':'Force10-S6000'}},
                PORT={p:dict(description='Webserver' if p=='Ethernet52' else '',admin_status='up') for p in switch.PORTS},
                VLAN_MEMBER={'Vlan100|Ethernet52':{'tagging_mode':'untagged'}}))
        interface=args[args.index('dev')+1]
        if args[:4]==('tc','-s','-j','filter'):
            return json.dumps(self.rows.get((interface,args[-1]),[]))
        if args[:3]==('tc','-j','qdisc'):
            return json.dumps([{'kind':'clsact'}] if interface in self.qdiscs else [])
        if args[:3]==('tc','qdisc','add'):
            self.qdiscs.add(interface);return ''
        direction=args[args.index('dev')+2];key=(interface,direction)
        if args[:3]==('tc','filter','add'):
            if self.fail_once and direction=='egress':
                self.fail_once=False;raise subprocess.CalledProcessError(1,args)
            self.rows.setdefault(key,[]).append(dict(pref=switch.PREF,kind='matchall',options=dict(handle=switch.HANDLE,
                actions=[dict(kind='mirred',mirred_action='mirror',direction='egress',to_dev='eth21',stats={'basic':{'packets':7}})])))
        elif args[:3]==('tc','filter','del'):
            self.rows[key]=[r for r in self.rows.get(key,[]) if r.get('pref')!=switch.PREF]
        else: raise AssertionError(args)
        return ''


class SwitchControlTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        root=Path(self.temp.name);self.kernel=Kernel()
        config=root/'config.json';config.write_text(json.dumps(manifest()))
        for name,value in [('CONFIG',config),('STATE',root/'state.json'),('run',self.kernel.run)]:
            scope=patch.object(switch,name,value);scope.start();self.addCleanup(scope.stop)
    def start(self,port='Ethernet4',direction='both'):
        return switch.operate(dict(action='start',port=port,direction=direction))
    def test_idle_ports_are_listed_and_description_vlan_are_live(self):
        result=switch.operate({'action':'ports'})
        self.assertEqual(len(result['ports']),20)
        empty=next(p for p in result['ports'] if p['port']=='Ethernet52')
        self.assertEqual(empty['description'],'Webserver')
        self.assertEqual(empty['vlans'],[dict(vlan='Vlan100',tagging='untagged')])
        self.assertTrue(empty['mappingValid'])
        self.assertNotIn('Ethernet80',[p['port'] for p in result['ports']])
    def test_start_same_request_port_switch_and_stop_preserve_unrelated_filters(self):
        foreign=dict(pref=100,kind='flower',options={'actions':[{'kind':'gact'}]})
        self.kernel.rows[('eth2','ingress')]=[foreign]
        self.assertEqual(self.start()['state'],'configured')
        before=len(self.kernel.calls)
        self.assertEqual(self.start()['state'],'configured')
        self.assertFalse(any(c[:3]==('tc','filter','add') for c in self.kernel.calls[before:]))
        self.start('Ethernet52','rx')
        self.assertEqual(self.kernel.rows[('eth2','ingress')],[foreign])
        self.assertTrue(self.kernel.rows[('eth14','ingress')])
        stopped=switch.operate({'action':'stop'})
        self.assertEqual(stopped['state'],'stopped')
        self.assertFalse(stopped['rulesInstalled'])
        self.assertEqual(self.kernel.rows[('eth2','ingress')],[foreign])
        self.assertEqual(switch.operate({'action':'stop'})['state'],'stopped')
    def test_partial_start_failure_rolls_back_old_source(self):
        self.start('Ethernet4','rx');self.kernel.fail_once=True
        with self.assertRaises(subprocess.CalledProcessError): self.start('Ethernet8','both')
        result=switch.operate({'action':'status'})
        self.assertTrue(result['rulesMatchDesired'])
        self.assertEqual(result['desired']['port'],'Ethernet4')
        self.assertFalse(self.kernel.rows.get(('eth3','ingress')))
    def test_unowned_reserved_filter_blocks_start_and_modified_rule_blocks_stop(self):
        self.kernel.rows[('eth2','ingress')]=[dict(pref=switch.PREF,kind='flower',options={'handle':switch.HANDLE})]
        with self.assertRaises(ValueError): self.start()
        self.assertFalse(switch.STATE.exists())
        self.kernel.rows.clear();self.start()
        self.kernel.rows[('eth2','ingress')][0]['options']['actions'][0]['to_dev']='eth0'
        before=copy.deepcopy(self.kernel.rows)
        with self.assertRaises(ValueError): switch.operate({'action':'stop'})
        self.assertEqual(before,self.kernel.rows)
    def test_reboot_missing_rules_is_degraded_and_never_automatically_restarted(self):
        self.start();self.kernel.rows.clear();self.kernel.calls.clear()
        result=switch.operate({'action':'status'})
        self.assertEqual(result['state'],'degraded')
        self.assertFalse(result['packetDeliveryVerified'])
        self.assertFalse(any(c[:3]==('tc','filter','add') for c in self.kernel.calls))
    def test_bad_input_never_reaches_a_kernel_command(self):
        for body in [dict(action='start',port='Ethernet80',direction='both'),
                     dict(action='start',port='Ethernet4; reboot',direction='both'),
                     dict(action='start',port='eth0',direction='both'),
                     dict(action='start',port='Ethernet4',direction=[]),dict(action='stop',lab=2)]:
            with self.assertRaises(ValueError): switch.operate(body)
        self.assertEqual(self.kernel.calls,[])


class HostKeyTests(unittest.TestCase):
    def test_serial_provisioning_pins_rsa_and_transfers_executable_discovery_script(self):
        import re
        sys.path.insert(0,str(ROOT/'SONIC'))
        import serial_bootstrap
        class Console:
            encoded=''
            def __init__(self,*args):pass
            def send(self,*args):pass
            def expect(self,pattern,*args):
                value=b'bash-5.2# '
                return value,re.search(pattern,value)
            def run(self,command,*args,**kwargs):
                chunk=re.search(r"printf '%s' '([A-Za-z0-9+/=]+)'",command)
                if chunk:self.encoded+=chunk[1]
                return b'CYBERLAB_CAPTURE_HOSTKEY:ssh-rsa AAAATEST\r\n'
            def close(self):pass
        console=Console()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'keys').mkdir();(root/'keys/lab1_ed25519').write_text('client-key')
            (root/'SW_LAN1.json').write_text(json.dumps({'management_address':'172.20.0.201'}))
            record=state()
            config={f'net{n}':'e1000e='+manifest()['ports'][p]['mac'] for n,p in enumerate(switch.PORTS,1)}
            config['net21']='e1000e='+record['switch_mac']
            with patch.object(provision.host,'STATE',root),patch.object(provision.host,'SWITCH_STATE',root), \
                 patch.object(provision.host,'load',return_value=record),patch.object(provision.host,'check_vm',return_value=config), \
                 patch.object(provision.host,'run',return_value=subprocess.CompletedProcess([],0,'ssh-ed25519 AAAACLIENT')), \
                 patch.object(provision.host,'save') as save,patch.object(serial_bootstrap,'Console',return_value=console):
                provision.install(1)
                self.assertTrue(save.call_args.args[0]['control_ready'])
            self.assertEqual((root/'keys/lab1_known_hosts').read_text(),'172.20.0.201 ssh-rsa AAAATEST\n')
            code=base64.b64decode(console.encoded).decode()
            compile(code,'capture-deploy.py','exec')
            self.assertIn('known_keys=host_keys()',code)
            self.assertNotIn('ssh_host_ed25519_key.pub',code)

    def test_rsa_only_configured_key_without_pub_file_is_derived_not_generated(self):
        with tempfile.TemporaryDirectory() as tmp:
            key=Path(tmp)/'custom_host_rsa';key.write_text('fixture-private-key')
            def execute(argv,**kwargs):
                if argv==['/usr/sbin/sshd','-T']:
                    return subprocess.CompletedProcess(argv,0,'hostkey '+str(key)+'\nhostkey '+str(Path(tmp)/'missing_ed25519')+'\n')
                self.assertEqual(argv,['ssh-keygen','-y','-P','','-f',str(key)])
                return subprocess.CompletedProcess(argv,0,'ssh-rsa AAAATEST comment\n')
            with patch.object(provision.subprocess,'run',side_effect=execute) as command:
                self.assertEqual(provision.host_keys(),['ssh-rsa AAAATEST'])
                self.assertEqual(command.call_count,2)
            self.assertFalse(Path(str(key)+'.pub').exists())
            self.assertEqual(key.read_text(),'fixture-private-key')

    def test_no_configured_key_stops_without_exporting_unrelated_keys(self):
        with patch.object(provision.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'port 22\n')) as command:
            with self.assertRaisesRegex(RuntimeError,'No supported SSH host key'):provision.host_keys()
            command.assert_called_once()
        output=b'echo CYBERLAB_CAPTURE_HOSTKEY:ssh-rsa AAAATEST\r\nCYBERLAB_CAPTURE_HOSTKEY:ssh-rsa AAAATEST\r\nCYBERLAB_CAPTURE_HOSTKEY:ssh-ed25519 AAAAOTHER\r\n'
        self.assertEqual(provision.verified_host_keys(output),['ssh-rsa AAAATEST','ssh-ed25519 AAAAOTHER'])
        with self.assertRaises(RuntimeError):provision.verified_host_keys(b'echo CYBERLAB_CAPTURE_HOSTKEY:ssh-rsa AAAATEST\r\n')

    @unittest.skipUnless(sys.platform=='linux' and os.environ.get('CYBERLAB_CAPTURE_NETNS_TEST')=='1','Real Linux sshd/ssh-keygen fixture')
    def test_real_sshd_rsa_only_key_with_missing_pub_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);key=root/'rsa_host_key';config=root/'sshd_config'
            real_run=subprocess.run
            real_run(['ssh-keygen','-q','-t','rsa','-b','2048','-N','','-f',str(key)],check=True)
            expected=Path(str(key)+'.pub').read_text().split()[:2]
            Path(str(key)+'.pub').unlink()
            config.write_text('HostKey '+str(key)+'\n')
            Path('/run/sshd').mkdir(exist_ok=True)
            def execute(argv,**kwargs):
                if argv==['/usr/sbin/sshd','-T']:argv=argv+['-f',str(config)]
                return real_run(argv,**kwargs)
            with patch.object(provision.subprocess,'run',side_effect=execute):
                keys=provision.host_keys()
            self.assertEqual(keys,[' '.join(expected)])
            self.assertEqual(provision.verified_host_keys(('CYBERLAB_CAPTURE_HOSTKEY:'+keys[0]+'\n').encode()),keys)
            self.assertFalse(Path(str(key)+'.pub').exists())


class BrokerAndBootstrapTests(unittest.TestCase):
    def test_guac_bootstrap_reads_existing_credentials_and_never_prepares_switch(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(host,'STATE',Path(tmp)), \
             patch.object(host,'run') as command,patch.object(host,'guest_exec') as guest_exec, \
             patch.object(host,'host_service') as service:
            record=state()
            with patch.object(host,'load',return_value=record):
                with self.assertRaisesRegex(ValueError,'Installér SONiC-switchen'):
                    host.guac_bootstrap(1)
                record.update(control_ready=True,switch_address='172.20.0.201')
                with self.assertRaisesRegex(ValueError,'Installér SONiC-switchen'):host.guac_bootstrap(1)
                keys=Path(tmp)/'keys';keys.mkdir()
                (keys/'lab1_ed25519').write_text('fixture-key')
                (keys/'lab1_known_hosts').write_text('fixture-pinned-host')
                before={p.name:p.read_bytes() for p in keys.iterdir()}
                _,code=host.guac_bootstrap(1)
                compile(code,'guac-bootstrap.py','exec')
                self.assertEqual(before,{p.name:p.read_bytes() for p in keys.iterdir()})
            command.assert_not_called();guest_exec.assert_not_called();service.assert_not_called()

    def test_broker_never_accepts_a_target_or_disables_host_key_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=Path(tmp)/'config';config.write_text(json.dumps(dict(state(),switch_address='172.20.0.201')))
            with patch.object(broker,'CONFIG',config),patch.object(broker.subprocess,'run',return_value=
                    subprocess.CompletedProcess([],0,json.dumps(dict(ok=True,result={'state':'stopped'})))) as command:
                self.assertEqual(broker.request('stop',{}),{'state':'stopped'})
                args=command.call_args.args[0]
                self.assertIn('StrictHostKeyChecking=yes',args)
                self.assertIn('BatchMode=yes',args)
                self.assertEqual(args[-1],'admin@172.20.0.201')
                self.assertNotIn('shell',command.call_args.kwargs)
                command.reset_mock()
                with self.assertRaises(ValueError): broker.request('start',dict(port='Ethernet4',direction='both',host='other'))
                command.assert_not_called()

    def test_viewer_restart_uses_only_fixed_service_outside_nat_sandbox_and_rejects_targets(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=Path(tmp)/'config';config.write_text(json.dumps(state()))
            with patch.object(broker,'CONFIG',config),patch.object(broker.subprocess,'run',return_value=
                    subprocess.CompletedProcess([],0,'{"restarted":true,"interface":"mirror0"}')) as command:
                self.assertEqual(broker.request('restart-viewer',{}),{'restarted':True,'interface':'mirror0'})
                self.assertEqual(command.call_args.args[0],['systemctl','start','cyberlab-capture-viewer-restart.service'])
                self.assertNotIn('shell',command.call_args.kwargs)
                command.reset_mock()
                for body in ({'container':'other'},{'host':'other'},{'port':'Ethernet4'}):
                    with self.assertRaises(ValueError):broker.request('restart-viewer',body)
                command.assert_not_called()
        unit=guest.restart_service()
        self.assertIn('ExecStart=/usr/bin/python3 /opt/cyberlab-capture/runtime.py restart-viewer',unit)
        self.assertIn('Type=oneshot',unit)
        self.assertNotIn('WantedBy=',unit)  # On demand only, not at every boot.

    def test_viewer_restart_validates_owned_container_and_reattaches_capture(self):
        with patch.object(guest,'container',return_value=docker_item()),patch.object(guest,'run') as command, \
             patch.object(guest,'attach',return_value=True) as attach:
            self.assertEqual(guest.restart_viewer(state()),dict(restarted=True,interface='mirror0'))
            command.assert_called_once_with('docker','restart','--time','5',guest.CONTAINER)
            attach.assert_called_once_with(state())
        for result in (None,):
            with patch.object(guest,'container',return_value=result),patch.object(guest,'run') as command:
                with self.assertRaises(RuntimeError):guest.restart_viewer(state())
                command.assert_not_called()
        with patch.object(guest,'container',side_effect=RuntimeError('Foreign container')),patch.object(guest,'run') as command:
            with self.assertRaises(RuntimeError):guest.restart_viewer(state())
            command.assert_not_called()
    def test_first_boot_render_includes_control_and_frontend_and_preserves_no_capture_path(self):
        sys.path.insert(0,str(ROOT))
        import yaml
        cloud=(ROOT/'GUACVM/GUACVM_userdata.yaml').read_text(encoding='utf-8')
        from GUACVM import prepare_install
        config=yaml.safe_load(cloud)
        self.assertEqual(config['runcmd'][0],'set -eu')
        self.assertEqual(config['power_state']['condition'],'test -f /var/lib/cyberlab-guac-ready')
        self.assertFalse(any(f['path'].startswith('/opt/cyberlab-capture') for f in config['write_files']))
        with tempfile.TemporaryDirectory() as tmp,patch.object(host,'load',return_value=dict(state(),switch_address='172.20.0.201')), \
             patch.object(host,'capture_credentials',return_value=dict(private_key='fixture-private-key',known_hosts='fixture-known-host')), \
             patch.object(host,'host_service'):
            target=Path(tmp)/'userdata.yaml';target.write_text(prepare_install.render(cloud,1,['GUACVM']),encoding='utf-8')
            original_read=Path.read_text
            def no_mutable_asset_reads(path,*args,**kwargs):
                if ROOT/'GUACVM' in path.parents:raise AssertionError('Fresh capture bootstrap must use the prepared snapshot')
                return original_read(path,*args,**kwargs)
            with patch.object(Path,'read_text',no_mutable_asset_reads):host.render_guac(1,target)
            rendered=yaml.safe_load(target.read_text(encoding='utf-8'))
            item=next(f for f in rendered['write_files'] if f['path']=='/opt/cyberlab-capture/bootstrap.py')
            code=base64.b64decode(item['content']).decode()
            compile(code,'firstboot-capture.py','exec')
            self.assertEqual(item['permissions'],'0600')
            with self.assertRaises(ValueError): host.render_guac(1,target)
            self.assertNotIn('GuacVM Wireshark image / capture namespace',code)


@unittest.skipUnless(os.environ.get('CYBERLAB_CAPTURE_NETNS_TEST')=='1' and sys.platform=='linux',
                     'Explicit Linux root TC packet test')
class RealMirrorTests(unittest.TestCase):
    def test_real_tc_copies_packets_then_stops_and_switches_source(self):
        import uuid
        ns='mirror-'+uuid.uuid4().hex[:6]
        def ip(*args): return subprocess.run(['ip','netns','exec',ns,'ip',*args],check=True,capture_output=True)
        subprocess.run(['ip','netns','add',ns],check=True)
        try:
            for n in range(1,22):
                if n in (2,21): ip('link','add',f'eth{n}','type','veth','peer','name',f'peer{n}')
                else: ip('link','add',f'eth{n}','type','dummy')
                ip('link','set',f'eth{n}','address',f'02:00:00:00:00:{n:02x}','up')
            for name in ('peer2','peer21'): ip('link','set',name,'up','promisc','on')
            with tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);cfg=root/'config.json';cfg.write_text(json.dumps(manifest()))
                runner=root/'request.py'
                runner.write_text('import importlib.util,json,sys\nfrom pathlib import Path\n'
                    's=importlib.util.spec_from_file_location("control",'+repr(str(ROOT/'SONIC/capture_control.py'))+');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)\n'
                    'm.CONFIG=Path('+repr(str(cfg))+');m.STATE=Path('+repr(str(root/'session.json'))+')\n'
                    'print(json.dumps(m.main()))\n')
                def call(value):
                    result=subprocess.run(['ip','netns','exec',ns,sys.executable,str(runner)],
                                          input=json.dumps(value),capture_output=True,text=True,check=True,timeout=20)
                    return json.loads(result.stdout)
                probe='''import socket,time,json
c=socket.socket(socket.AF_PACKET,socket.SOCK_RAW,socket.htons(3));c.bind(('peer21',0));c.settimeout(.2)
s=socket.socket(socket.AF_PACKET,socket.SOCK_RAW);s.bind(('peer2',0))
frame=bytes.fromhex('02000000000202000000004288b5')+b'cyberlab-owned-mirror-probe'+bytes(32)
s.send(frame);end=time.monotonic()+1;found=False
while time.monotonic()<end:
    try:
        if b'cyberlab-owned-mirror-probe' in c.recv(4096): found=True;break
    except TimeoutError: pass
print(json.dumps(found))
'''
                def received():
                    result=subprocess.run(['ip','netns','exec',ns,sys.executable,'-c',probe],capture_output=True,text=True,check=True,timeout=5)
                    return json.loads(result.stdout)
                self.assertEqual(call(dict(action='start',port='Ethernet4',direction='both'))['state'],'configured')
                self.assertTrue(received())
                call(dict(action='start',port='Ethernet8',direction='rx'))
                self.assertFalse(received())
                self.assertEqual(call(dict(action='stop'))['state'],'stopped')
                self.assertFalse(received())
        finally: subprocess.run(['ip','netns','del',ns],check=False)


if __name__=='__main__': unittest.main()

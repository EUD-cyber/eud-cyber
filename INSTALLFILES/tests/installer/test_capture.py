"""Capture ownership, fail-closed transport and real Linux NIC namespace isolation."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import uuid

ROOT = Path(__file__).resolve().parents[2]


def module(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT/relative)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


host = module('capture_host', 'CAPTURE/host.py')
guest = module('capture_guest', 'GUACVM/capture/runtime.py')


def state():
    return dict(version=1, lab=1, name='SW_LAN1', bridge='SW_LAN1_MIRROR',
                switch_vmid=1901, guac_vmid=1001,
                switch_mac='02:00:00:00:01:01', capture_mac='02:00:00:00:01:02',
                protected_macs=['02:00:00:00:01:03', '02:00:00:00:01:04'])


def docker_item(pid=123):
    return dict(Config={'Labels': {'cyberlab.capture': guest.OWNER}},
                HostConfig={'NetworkMode': guest.NETWORK, 'Privileged': False},
                NetworkSettings={'Networks': {guest.NETWORK: {}}},
                State={'Pid': pid, 'Running': True})


class CaptureTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform == 'linux', 'Linux Bash installer fixture')
    def test_ordinary_ovs_installs_no_capture_even_with_old_switch_state(self):
        for mode in ('ovs', 'sonic'):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                for directory in ('GUACVM/STATE', 'LOGS', 'CAPTURE', 'bin'):
                    (root/directory).mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT/'GUACVM/GUACVM_installer.sh', root/'install.sh')
                (root/'GUACVM/STATE/lab1.env').write_text('GUAC_IP_ADDR=ip=dhcp\nGUAC_DNS_SERVER=\n')
                (root/'noble-server-cloudimg-amd64.img').touch()
                (root/'CAPTURE/old-switch-state.json').write_text('{"ready":true}')
                (root/'GUACVM/prepare_install.py').write_text('print("fixture manifest")\n')
                (root/'CAPTURE/host.py').write_text('import sys\nwith open("events","a") as f: f.write("capture "+sys.argv[1]+"\\n")\n')
                qm = root/'bin/qm'
                qm.write_text('''#!/usr/bin/env python3
import sys
from pathlib import Path
args=sys.argv[1:]
if args[0]=='status':
    if not Path('created').exists(): sys.exit(2)
    print('status: stopped')
elif args[0]=='list': print('VMID NAME STATUS')
else:
    with open('events','a') as f: f.write('qm '+args[0]+'\\n')
    if args[0]=='create': Path('created').touch()
''')
                qm.chmod(0o755)
                env=dict(os.environ,PATH=str(root/'bin')+':'+os.environ['PATH'],CYBERLAB_NETWORK_MODE=mode)
                result=subprocess.run(['bash','install.sh','1'],cwd=root,env=env,capture_output=True,text=True,timeout=20)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                events=(root/'events').read_text().splitlines()
                capture=[x for x in events if x.startswith('capture ')]
                if mode=='ovs': self.assertEqual(capture,[])
                else:
                    self.assertEqual(capture,['capture prepare-guac','capture render-guac'])
                    self.assertLess(events.index('capture render-guac'),events.index('qm snapshot'))
                    self.assertEqual(events.count('qm start'),2)  # first boot, then post-snapshot boot

    def test_isolated_compose_has_no_host_access_and_uses_verified_digest(self):
        image = json.loads((ROOT/'GUACVM/capture/image.json').read_text())['image']
        config = guest.compose(image)
        service = config['services']['wireshark']
        self.assertNotIn('network_mode', service)
        self.assertNotIn('ports', service)
        self.assertNotIn('privileged', service)
        self.assertEqual(service['networks'], [guest.NETWORK])
        self.assertFalse(any('docker.sock' in x or '/proc:' in x for x in service['volumes']))
        self.assertIn('/opt/guacamole/data/capture-files/content:/captures:ro',service['volumes'])
        self.assertIn('/opt/guacamole/data/capture-files/saved:/captures/saved',service['volumes'])
        self.assertEqual(service['environment']['SUBFOLDER'], '/wireshark/')
        self.assertIn('@sha256:', service['image'])
        with self.assertRaises(ValueError):
            guest.compose('lscr.io/linuxserver/wireshark:latest')

    def test_capture_mac_must_not_be_wan_or_oobm(self):
        config = state()
        self.assertEqual(guest.validate(config), config['capture_mac'])
        for mac in config['protected_macs']:
            config['capture_mac'] = mac
            with self.assertRaises(ValueError):
                guest.validate(config)

    def test_single_guac_capture_preflight_is_read_only_and_refuses_unready_or_foreign_switch(self):
        config=state()
        for case in ('ready','not-ready','foreign-mac','foreign-bridge','live-guac'):
            with tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                topology=dict(ready=case!='not-ready',topology='single-20-v1',switch_vmid=1901)
                (root/'SW_LAN1.json').write_text(json.dumps(topology))
                net=root/'interfaces';net.write_text(host.stanza(config['bridge']))
                before=net.read_bytes()
                nic='02:00:00:00:ff:ff' if case=='foreign-mac' else config['switch_mac']
                def command(*args,**kwargs):
                    if args[0]=='pvesh': out=json.dumps([{'vmid':1001}] if case=='live-guac' else [{'vmid':1901}])
                    elif 'external_ids:cyberlab_capture' in args: out='lab2' if case=='foreign-bridge' else 'lab1'
                    else: out=''
                    return subprocess.CompletedProcess(args,0,out)
                with patch.object(host,'load',return_value=config),patch.object(host,'SWITCH_STATE',root), \
                     patch.object(host,'INTERFACES',net),patch.object(host,'check_ports'),patch.object(host,'capture_credentials'), \
                     patch.object(host,'check_vm',return_value={'net21':'e1000e='+nic+',bridge='+config['bridge']}), \
                     patch.object(host,'run',side_effect=command) as commands:
                    if case=='ready': host.check_guac(1)
                    else:
                        with self.assertRaises(ValueError): host.check_guac(1)
                    self.assertFalse(any('set' in c.args or 'add-br' in c.args for c in commands.call_args_list))
                self.assertEqual(net.read_bytes(),before)

    def test_replacement_guac_can_get_a_new_vmid_only_after_old_owner_is_gone(self):
        config=state()
        nic='virtio=02:00:00:00:ff:01,bridge=SW_LAN1_MIRROR'
        data={'net0':'virtio='+config['protected_macs'][0], 'net1':'virtio='+config['protected_macs'][1]}
        for previous_exists in (False,True):
            record=copy.deepcopy(config)
            def command(*args,**kwargs):
                if args[0]=='pvesh': return subprocess.CompletedProcess(args,0,json.dumps([{'vmid':1001}] if previous_exists else []))
                return subprocess.CompletedProcess(args,0,'')
            with tempfile.TemporaryDirectory() as tmp,patch.object(host,'VM_CONFIGS',Path(tmp)), \
                 patch.object(host,'load',return_value=record),patch.object(host,'check_vm',return_value=data), \
                 patch.object(host,'check_ports'),patch.object(host,'save'),patch.object(host,'run',side_effect=command), \
                 patch.object(host,'new_mac',return_value='02:00:00:00:ff:01'),patch.object(host,'config',return_value={'net2':nic}):
                if previous_exists:
                    with self.assertRaisesRegex(ValueError,'another GuacVM'): host.prepare_guac(1,1015)
                else:
                    result=host.prepare_guac(1,1015)
                    self.assertEqual(result['guac_vmid'],1015)
                    self.assertEqual(result['capture_mac'],'02:00:00:00:ff:01')

    def test_foreign_or_host_network_container_is_rejected(self):
        for change in ('host', 'foreign', 'privileged', 'extra-network'):
            item = docker_item()
            if change == 'host': item['HostConfig']['NetworkMode'] = 'host'
            if change == 'foreign': item['Config']['Labels'] = {}
            if change == 'privileged': item['HostConfig']['Privileged'] = True
            if change == 'extra-network': item['NetworkSettings']['Networks']['guac-wan'] = {}
            with patch.object(guest, 'run', return_value=subprocess.CompletedProcess([], 0, json.dumps([item]))):
                with self.assertRaises(RuntimeError): guest.container()

    def test_network_stanza_preserves_host_config_and_refuses_foreign_options(self):
        original = 'auto vmbr0\niface vmbr0 inet static\n    address 10.1.1.100/24\n'
        result = host.network_text(original, 'SW_LAN1_MIRROR', False)
        self.assertTrue(result.startswith(original))
        self.assertEqual(host.network_text(result, 'SW_LAN1_MIRROR', True), result)
        with self.assertRaises(ValueError): host.network_text(result, 'SW_LAN1_MIRROR', False)
        with self.assertRaises(ValueError):
            host.network_text(result+'    bridge-ports nic0\n', 'SW_LAN1_MIRROR', True)
        names = [host.identity(i)[1] for i in range(1,17)]
        self.assertEqual(len(set(names)), 16)
        self.assertTrue(all(len(x) <= 15 for x in names))

    def test_transport_atomically_replaces_only_its_cookie_and_drops_reverse_traffic(self):
        config = state()
        sw = dict(net21='e1000e='+config['switch_mac']+',bridge='+config['bridge'])
        guac = dict(net2='virtio='+config['capture_mac']+',bridge='+config['bridge'])
        for target in ('7', '[]'):
            bundles = []
            def command(*args, **kwargs):
                if 'ofport' in args:
                    return subprocess.CompletedProcess(args, 0, '5' if 'tap1901i21' in args else target)
                if 'bundle' in args: bundles.append(Path(args[-1]).read_text())
                return subprocess.CompletedProcess(args, 0, '')
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)/'interfaces';path.write_text(host.stanza(config['bridge']))
                with patch.object(host, 'INTERFACES', path), patch.object(host, 'check_ports'), \
                     patch.object(host, 'check_vm', side_effect=[sw, guac]), patch.object(host, 'run', side_effect=command):
                    host.reconcile(config)
            self.assertEqual(len(bundles), 1)
            self.assertTrue(bundles[0].startswith('flow delete cookie='+host.COOKIE+'/-1'))
            self.assertIn('priority=20000,actions=drop', bundles[0])
            if target == '7':
                self.assertIn('in_port=5,actions=output:7', bundles[0])
                self.assertIn('in_port=7,actions=drop', bundles[0])
            else:
                self.assertNotIn('output:', bundles[0])

    def test_changed_mac_blocks_transport_before_ovs_mutations(self):
        config = state()
        wrong = {'net21': 'e1000e=02:00:00:00:ff:ff,bridge=SW_LAN1_MIRROR'}
        with patch.object(host, 'check_vm', return_value=wrong), patch.object(host, 'run') as command:
            with self.assertRaises(ValueError): host.reconcile(config)
        command.assert_not_called()

    def test_occupied_switch_nic_is_not_replaced(self):
        data = dict(name='lab1-sonicsw01', net0='e1000e=02:00:00:00:01:01,bridge=lab1_oobm',
                    net21='e1000e=02:00:00:00:01:02,bridge=some-other-network')
        with tempfile.TemporaryDirectory() as tmp, patch.object(host, 'STATE', Path(tmp)), \
             patch.object(host, 'check_vm', return_value=data), patch.object(host, 'run') as command:
            with self.assertRaisesRegex(ValueError, 'occupied'): host.prepare_switch(1,1901)
            command.assert_not_called()

    def test_cleanup_refuses_live_owned_vms_before_touching_network(self):
        with patch.object(host,'load',return_value=state()), patch.object(host,'run',return_value=
                subprocess.CompletedProcess([],0,json.dumps([{'vmid':1001}]))) as command:
            with self.assertRaisesRegex(ValueError,'deleted first'): host.remove(1)
            self.assertEqual(command.call_count,1)

    def test_addressed_capture_nic_is_not_moved(self):
        def command(*args, **kwargs):
            if args[:2]==('docker','inspect'):
                return subprocess.CompletedProcess(args,0,json.dumps([docker_item()]))
            items=[] if args[0]=='nsenter' else [dict(ifname='ens20', address=state()['capture_mac'],
                                                   addr_info=[{'family':'inet','scope':'global'}])]
            return subprocess.CompletedProcess(args,0,json.dumps(items))
        with patch.object(guest,'run',side_effect=command) as commands:
            with self.assertRaisesRegex(RuntimeError,'address or master'): guest.attach(state())
            self.assertFalse(any('set' in call.args for call in commands.call_args_list))

    def test_sonic_mirror_does_not_consume_a_data_port_or_join_a_vlan(self):
        sys.path.insert(0, str(ROOT/'SONIC'))
        import guest_config
        original = {'DEVICE_METADATA': {'localhost': {'hwsku': 'Force10-S6000'}},
                    'PORT': {name: {} for name in guest_config.EXPECTED_PORTS}}
        config = guest_config.clean_config(original, capture=True)
        self.assertEqual(config['PORT']['Ethernet80']['admin_status'], 'up')
        self.assertIn('MIRROR', config['PORT']['Ethernet80']['description'])
        self.assertEqual(len(config['VLAN_MEMBER']), 20)
        self.assertFalse(any('Ethernet80' in key for key in config['VLAN_MEMBER']))
        self.assertNotIn('MIRROR_SESSION', config)

    def test_nginx_fragment_matches_new_install_and_has_no_static_upstream_dependency(self):
        fragment = (ROOT/'GUACVM/capture/nginx-location.conf').read_text()
        self.assertIn(fragment, (ROOT/'GUACVM/nginx/nginx.conf').read_text())
        self.assertIn('resolver 127.0.0.11', fragment)
        self.assertIn('proxy_pass $capture_backend$request_uri', fragment)


@unittest.skipUnless(os.environ.get('CYBERLAB_CAPTURE_NETNS_TEST') == '1' and sys.platform == 'linux',
                     'Explicit Linux root namespace integration test')
class NamespaceTests(unittest.TestCase):
    def test_real_ovs_bundle_preserves_other_cookies_and_replaces_changed_ofports(self):
        cable = state()['bridge']
        sw = 'tap1901i21'
        guac = 'tap1001i2'
        subprocess.run(['ovs-vsctl','add-br',cable],check=True)
        try:
            for nic in (sw,guac):
                subprocess.run(['ovs-vsctl','add-port',cable,nic,'--','set','Interface',nic,'type=internal'],check=True)
            subprocess.run(['ovs-ofctl','add-flow',cable,'cookie=0x123,priority=10,actions=drop'],check=True)
            data = state()
            switch = {'net21':'e1000e='+data['switch_mac']+',bridge='+cable}
            endpoint = {'net2':'virtio='+data['capture_mac']+',bridge='+cable}
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/'interfaces';path.write_text(host.stanza(cable))
                with patch.object(host,'INTERFACES',path), patch.object(host,'check_ports'), \
                     patch.object(host,'check_vm',side_effect=lambda s,guac=False: endpoint if guac else switch):
                    host.reconcile(data)
                    for _ in range(2):
                        subprocess.run(['ovs-vsctl','del-port',cable,guac],check=True)
                        host.reconcile(data)
                        missing=subprocess.check_output(['ovs-ofctl','-O','OpenFlow14','dump-flows',cable],text=True)
                        self.assertNotIn('output:',missing)
                        subprocess.run(['ovs-vsctl','add-port',cable,guac,'--','set','Interface',guac,'type=internal'],check=True)
                        host.reconcile(data)
                    flows=subprocess.check_output(['ovs-ofctl','-O','OpenFlow14','dump-flows',cable],text=True)
                    self.assertIn('cookie=0x123',flows)
                    self.assertEqual(flows.count('cookie='+host.COOKIE),3)
                    self.assertIn('actions=output:',flows)
        finally:
            subprocess.run(['ovs-vsctl','--if-exists','del-br',cable],check=False)

    def test_capture_nic_isolated_by_mac_and_recovers_after_container_recreation(self):
        self.assertEqual(os.geteuid(), 0)
        suffix = uuid.uuid4().hex[:6]
        ns = 'cap-'+suffix
        port = 'cap'+suffix
        peer = 'peer'+suffix
        protected = 'wan'+suffix
        processes = []
        actual_run = guest.run
        config = state()
        try:
            subprocess.run(['ip','netns','add',ns], check=True)
            subprocess.run(['ip','link','add',port,'type','veth','peer','name',peer], check=True)
            subprocess.run(['ip','link','set',port,'address',config['capture_mac']], check=True)
            subprocess.run(['ip','link','add',protected,'type','dummy'], check=True)
            subprocess.run(['ip','link','set',protected,'address',config['protected_macs'][0]], check=True)
            subprocess.run(['ip','addr','add','192.0.2.10/24','dev',protected], check=True)
            before = json.loads(subprocess.check_output(['ip','-j','address','show','dev',protected]))
            for attempt in range(2):
                process = subprocess.Popen(['ip','netns','exec',ns,'sleep','120'])
                processes.append(process)
                # ip-netns exec must have completed setns before inspection.
                import time
                for retry in range(100):
                    if os.readlink(f'/proc/{process.pid}/ns/net') != os.readlink('/proc/self/ns/net'): break
                    time.sleep(.01)
                def command(*args, **kwargs):
                    if args[:2] == ('docker','inspect'):
                        if args[2] == guest.CONTAINER:
                            return subprocess.CompletedProcess(args, 0, json.dumps([docker_item(process.pid)]))
                        return subprocess.CompletedProcess(args, 1, '')
                    return actual_run(*args, **kwargs)
                with patch.object(guest,'run',side_effect=command):
                    self.assertTrue(guest.attach(config))
                    self.assertTrue(guest.attach(config))  # Idempotent while already attached.
                links = json.loads(subprocess.check_output(['nsenter','-t',str(process.pid),'-n','--','ip','-j','address']))
                self.assertEqual({i['ifname'] for i in links}, {'lo','mirror0'})
                mirror = next(i for i in links if i['ifname']=='mirror0')
                self.assertEqual(mirror['addr_info'], [])
                self.assertIn('PROMISC', mirror['flags'])
                after = json.loads(subprocess.check_output(['ip','-j','address','show','dev',protected]))
                self.assertEqual(before, after)
                # Kernel returns physical devices to the initial namespace on
                # destruction. Model that return explicitly for a veth fixture.
                subprocess.run(['nsenter','-t',str(process.pid),'-n','--','ip','link','set','mirror0','netns',str(os.getpid())],check=True)
                process.terminate();process.wait(timeout=10)
        finally:
            for process in processes:
                if process.poll() is None: process.terminate();process.wait(timeout=10)
            subprocess.run(['ip','netns','del',ns],check=False)
            for nic in (port, peer, protected, 'mirror0'):
                # mirror0 here is only our test interface, identified by MAC.
                result = subprocess.run(['ip','-j','link','show','dev',nic],capture_output=True,text=True)
                if result.returncode == 0:
                    actual = json.loads(result.stdout)[0]
                    if nic != 'mirror0' or actual.get('address') == config['capture_mac']:
                        subprocess.run(['ip','link','del',nic],check=False)


if __name__ == '__main__': unittest.main()

"""Mobile Single sprint: network policy, port compatibility and VM write guards."""
import copy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch, Mock
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'SONIC'))
from MOBILE import network
import installer_menu as menu
import single_vm_install as single
import guest_config
import big_network
import switch_ports
spec = importlib.util.spec_from_file_location('android_install', ROOT/'ANDROID01/install.py')
android = importlib.util.module_from_spec(spec)
spec.loader.exec_module(android)


class MobileTests(unittest.TestCase):
    def test_android_is_single_only_with_captured_hardware_and_flag_isolation(self):
        from test_installer_menu import Screen, FAKE_CURSES
        profiles = {p: menu.hardware(ROOT, p, {'ANDROID01_MEM':'6144'}) for p in ('Big','Mini')}
        self.assertNotIn('ANDROID01', menu.OPTIONS)
        self.assertNotIn('ANDROID01', [v[0] for v in menu.VMS])
        with self.assertRaises(ValueError):
            menu.validate_selection(dict(profile='Big',labs=1,components=['ANDROID01']))
        for profile in profiles:
            vm, row, env = single.single_environment(dict(vm='ANDROID01',profile=profile), profiles,
                dict(ANDROID01_MEM='1', ANDROID01_BRIDGE='foreign', CYBERLAB_MOBILE_ENABLED='0'))
            self.assertEqual(row['memory_mib'], 6144)
            self.assertEqual(env['ANDROID01_MEM'], '6144')
            self.assertEqual(env['CYBERLAB_MOBILE_ENABLED'], '1')
            self.assertNotIn('ANDROID01_BRIDGE', env)
            with patch.dict(sys.modules, {'curses':FAKE_CURSES}):
                view = menu.Menu(profiles)
                view.vm_cursor = menu.SINGLE_VMS.index(vm)
                view.stage = 'single'
                self.assertTrue(view.draw(Screen(size=(24,76))))
                view.handle(10)
                screen = Screen(size=(24,76))
                view.draw(screen)
                self.assertIn('6 GiB RAM', screen.lines[5])
        _, _, env = single.single_environment(dict(vm='KALI01',profile='Big'),profiles,
                                                dict(CYBERLAB_MOBILE_ENABLED='1'))
        self.assertEqual(env['CYBERLAB_MOBILE_ENABLED'], '0')
        for invalid in ({'ANDROID01_MEM':'1024'}, {'ANDROID01_HDD':'512M'}, {'ANDROID01_CPU':'0'}):
            with self.assertRaises(ValueError): menu.android_hardware(invalid)

    def test_generated_lan4_dhcp_and_policy_order_preserve_existing_interfaces(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'config.xml'
            path.write_text('<opnsense><interfaces><lan><if>vtnet0</if></lan><opt1/><opt2/><opt3><if>vtnet4</if></opt3></interfaces>'
                            '<filter><rule><type>pass</type><interface>lan</interface><descr>old pass</descr></rule></filter></opnsense>')
            old = ET.parse(path).find('interfaces/lan/if').text
            network.add_lan4(path, 16)
            root = ET.parse(path).getroot()
            self.assertEqual(root.findtext('interfaces/lan/if'), old)
            self.assertEqual(root.findtext('interfaces/opt4/if'), 'vtnet5')
            self.assertEqual(root.findtext('interfaces/opt4/ipaddr'), '192.168.4.1')
            self.assertEqual(root.findtext('dnsmasq/interface'), 'opt4')
            self.assertEqual(root.findtext('dnsmasq/port'), '0')
            self.assertEqual(root.findtext('dnsmasq/hosts/hwaddr'), '02:cb:04:00:00:10')
            self.assertEqual(root.findtext('dnsmasq/hosts/ip'), '192.168.4.40')
            self.assertEqual(root.findtext('dnsmasq/dhcp_ranges/start_addr'), '192.168.4.40')
            options = {o.findtext('option'):o.findtext('value') for o in root.findall('dnsmasq/dhcp_options')}
            self.assertEqual(options, {'3':'192.168.4.1','6':'192.168.4.1'})
            rules = root.findall('filter/rule')
            self.assertEqual([r.findtext('type') for r in rules[:5]], ['block']*4+['pass'])
            mobile = [r for r in rules if r.findtext('interface') == 'opt4']
            block = next(i for i,r in enumerate(mobile) if r.findtext('destination/address') == '192.168.0.0/16')
            web = next(i for i,r in enumerate(mobile) if r.findtext('destination/port') == '443')
            self.assertLess(block, web)
            self.assertFalse(any(r.findtext('ipprotocol') != 'inet' for r in mobile))
            before = path.read_bytes()
            with self.assertRaises(ValueError): network.add_lan4(path,16)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(len({network.android_mac(lab) for lab in range(1,17)}),16)
            for lab in (0,17,True):
                with self.assertRaises(ValueError): network.android_mac(lab)

    def test_lan4_ovs_bridge_has_no_host_address_and_refuses_foreign_definition(self):
        with tempfile.TemporaryDirectory() as tmp:
            interfaces=Path(tmp)/'interfaces'
            interfaces.write_text('auto lo\niface lo inet loopback\n')
            calls=[]
            def run(args, **kw):
                calls.append(args)
                return SimpleNamespace(returncode=2 if args[:2]==['ovs-vsctl','br-exists'] else 1)
            network.prepare_bridge(1,apply=True,interfaces=interfaces,run=run)
            text=interfaces.read_text()
            self.assertIn('iface lab1_lan4 inet manual\n    ovs_type OVSBridge', text)
            self.assertNotIn('address', text)
            self.assertIn(['ovs-vsctl','add-br','lab1_lan4'], calls)
            self.assertFalse(any('ifreload' in c for c in calls))
            interfaces.write_text('iface lab1_lan4 inet static\n    address 10.1.1.1/24\n')
            with self.assertRaises(ValueError): network.prepare_bridge(1,apply=True,interfaces=interfaces,run=run)

    def test_vlan400_is_fixed_and_legacy_switches_remain_usable_for_other_roles(self):
        plan=guest_config.load_plan()
        self.assertEqual([(r['ethernet'],r.get('role'),r.get('nic')) for r in plan if r['vlan']==400],
                         [('Ethernet52','OPNSENSE','net5'),('Ethernet56','ANDROID01','net0')])
        self.assertNotIn('LAN4_BRIDGE',big_network.endpoint_bridges(1,'OPNSENSE'))
        self.assertEqual(big_network.endpoint_bridges(16,'ANDROID01'), {'BRIDGE':'L16_SW1_Eth56'})
        legacy=copy.deepcopy(plan)
        for row in legacy:
            if row['vlan']==400:
                row['vlan']=100
                for key in ('role','nic','variable'): row.pop(key)
        with tempfile.TemporaryDirectory() as tmp:
            state=Path(tmp);(state/'configs').mkdir()
            (state/'SW_LAN1.json').write_text(json.dumps(dict(switch_vmid=1901,topology='single-20-v1',ready=True,port_plan=legacy)))
            run=lambda *a,**k:SimpleNamespace(stdout=json.dumps([dict(vmid=1901,name='lab1-sonicsw01')]))
            with patch.object(switch_ports,'VM_CONFIGS',state/'configs'):
                single.detect_single_network(('WAZUH',),1,{},state_root=state,run=run)
                with self.assertRaisesRegex(ValueError,'VLAN400'):
                    single.detect_single_network(('ANDROID01',),1,{'CYBERLAB_MOBILE_ENABLED':'1'},state_root=state,run=run)

    def test_single_gateway_prepares_both_isolated_bridges_before_vm_creation(self):
        vm=next(v for v in menu.SINGLE_VMS if v[0]=='OPNSENSE')
        calls=[]
        single.execute_lab_vm(vm,2,dict(CYBERLAB_MOBILE_ENABLED='1',CYBERLAB_OT_ENABLED='1'),
                              run=lambda args,**kw:calls.append(args))
        self.assertEqual(calls[0][-2:], [str(ROOT/'OPNSENSE/generate_config.sh'),'2'])
        self.assertEqual(calls[1][1],str(ROOT/'OT-SRV01/lan3.py'))
        self.assertEqual(calls[2][1],str(ROOT/'MOBILE/network.py'))
        self.assertEqual(calls[3][-2:], [str(ROOT/vm[3]),'2'])

    def test_iso_cache_verifies_before_publishing_and_rejects_partial_or_wrong_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'android.iso'
            data=b'known test ISO bytes'
            digest=hashlib.sha256(data).hexdigest()
            android.cache_iso(path,'https://example.test/a',digest,opener=lambda *a,**k:io.BytesIO(data))
            self.assertEqual(path.read_bytes(),data)
            with self.assertRaises(ValueError): android.cache_iso(path,'https://example.test/a','0'*64)
            path.unlink()
            with self.assertRaises(ValueError):
                android.cache_iso(path,'https://example.test/a','0'*64,opener=lambda *a,**k:io.BytesIO(data))
            self.assertEqual(list(Path(tmp).iterdir()),[])
        for env in ({'ANDROID01_ISO_URL':'https://example.test'}, {'ANDROID01_ISO_URL':'file:///etc/passwd','ANDROID01_ISO_SHA256':'0'*64}):
            with self.assertRaises(ValueError):android.image_settings(env)

    def test_download_progress_and_cached_verification_are_distinct(self):
        data=b'ISO progress fixture'
        digest=hashlib.sha256(data).hexdigest()
        response=io.BytesIO(data)
        response.headers={'Content-Length':str(len(data))}
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'android.iso'
            output=io.StringIO()
            with patch('sys.stdout',output):
                android.cache_iso(path,'https://example.test/a',digest,opener=lambda *a,**k:response)
            log=output.getvalue()
            self.assertIn('ISO download: 0.0%',log)
            self.assertIn('ISO download: 100.0%',log)
            self.assertLess(log.index('Download complete; checking ISO SHA256'),log.index('ISO SHA256 verified.'))
            output=io.StringIO()
            with patch('sys.stdout',output):
                android.cache_iso(path,'https://example.test/a',digest,opener=Mock(side_effect=AssertionError('cached file')))
            self.assertIn('Checking cached ISO SHA256',output.getvalue())
            self.assertNotIn('ISO download:',output.getvalue())
            path.unlink()
            response=io.BytesIO(data)
            response.headers={'Content-Length':str(len(data)+1)}
            with patch('sys.stdout',io.StringIO()),self.assertRaisesRegex(ValueError,'advertised size'):
                android.cache_iso(path,'https://example.test/a',digest,opener=lambda *a,**k:response)
            self.assertEqual(list(Path(tmp).iterdir()),[])

    def test_progress_throttles_and_omits_percentage_when_server_omits_size(self):
        now=[0.0]
        write=Mock()
        progress=android.Progress('ISO download',100*1024**2,write=write,clock=lambda:now[0])
        now[0]=1
        progress.update(10*1024**2)
        self.assertEqual(write.call_count,1)
        now[0]=10
        progress.update(50*1024**2)
        self.assertIn('50.0%',write.call_args.args[0])
        self.assertIn('5.0 MiB/s',write.call_args.args[0])
        self.assertIn('ETA 00:00:10',write.call_args.args[0])
        self.assertTrue(write.call_args.kwargs['flush'])
        unknown=android.Progress('ISO download',write=write,clock=lambda:now[0])
        now[0]=20
        unknown.update(50*1024**2)
        self.assertIn('50.0 MiB',write.call_args.args[0])
        self.assertNotIn('%',write.call_args.args[0])
        self.assertNotIn('ETA',write.call_args.args[0])

    def test_explicit_live_mode_keeps_the_single_nic_evaluation_workflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            calls=[]
            downloaded=[]
            def run(args,**kw):
                calls.append(args)
                if args[:2]==['pvesh','get']:
                    return SimpleNamespace(stdout=json.dumps([dict(vmid=1000,name='lab1-opnsense',status='running')]))
                if args[:2]==['pvesm','status']:
                    return SimpleNamespace(stdout='Name Type Status\nlocal dir active\n')
                if args[:2]==['pvesm','path']:
                    return SimpleNamespace(stdout=str(Path(tmp)/args[-1].split('/')[-1]))
                if args[:2]==['qm','config']:
                    return SimpleNamespace(stdout='net4: virtio,bridge=lab1_lan3\nnet5: virtio,bridge=lab1_lan4\n')
                return SimpleNamespace(stdout='')
            with patch.object(android,'check_mac'):
                vmid=android.create(1,{'ANDROID01_MODE':'live'},run=run,download=lambda *a:downloaded.append(a))
            self.assertEqual(vmid,1001)
            self.assertEqual(len(downloaded),1)
            create=next(c for c in calls if c[:2]==['qm','create'])
            self.assertEqual([s for s in create if s.startswith('--net')],['--net0'])
            self.assertIn('virtio=02:cb:04:00:00:01,bridge=lab1_lan4',create)
            self.assertIn('q35',create)
            self.assertNotIn('--args',create)
            self.assertFalse(any('snapshot' in c or 'destroy' in c for c in calls))
            calls.clear()
            with patch.object(android,'check_network',side_effect=ValueError('missing LAN4')), self.assertRaises(ValueError):
                android.create(1,{},run=run,download=Mock(side_effect=AssertionError('no download')))
            self.assertFalse(any(c[:2]==['qm','create'] for c in calls))

    def test_existing_mac_in_snapshot_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            configs=Path(tmp)
            (configs/'1050.conf').write_text('[baseline]\nnet1: virtio=02:CB:04:00:00:01,bridge=lab1_lan4\n')
            with self.assertRaisesRegex(ValueError,'1050.conf'):
                android.check_mac(network.android_mac(1), configs)

    def test_guacamole_profile_validates_without_inventing_a_guest_service(self):
        sys.path.insert(0,str(ROOT/'GUACVM/topology-api'))
        from install_catalog import connections
        profile=json.loads((ROOT/'ANDROID01/connections.json').read_text(encoding='utf-8'))
        self.assertEqual(connections(dict(version=1,lab=1,components=['ANDROID01'],
            mrnobodyRole='standalone',profiles=[profile])),[])

    @unittest.skipUnless(sys.platform=='linux' and shutil.which('bash'),'Linux shell integration')
    def test_real_gateway_generator_renders_mobile_only_when_enabled(self):
        with tempfile.TemporaryDirectory() as tmp:
            for enabled in ('0','1'):
                result=subprocess.run(['bash',str(ROOT/'OPNSENSE/generate_config.sh'),'1'],cwd=tmp,
                    env=dict(os.environ,CYBERLAB_OT_ENABLED='1',CYBERLAB_MOBILE_ENABLED=enabled,CYBERLAB_NETWORK_MODE='ovs'),
                    input='1\n',text=True,capture_output=True,timeout=10)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                root=ET.parse(Path(tmp)/'OPNSENSE/lab1/iso/conf/config.xml')
                self.assertEqual(root.find('interfaces/opt4') is not None,enabled=='1')


@unittest.skipUnless(sys.platform=='linux' and hasattr(os,'geteuid') and os.geteuid()==0,
                     'Linux root deployment orchestration with host commands stubbed')
class MobileDeploymentTests(unittest.TestCase):
    def test_full_foundation_opt_in_precedes_single_android_without_adding_a_component(self):
        import test_lab_mrnobody as fixture
        self.write=fixture.ForegroundAndWorkerTests.write.__get__(self)
        fixture.ForegroundAndWorkerTests.setUp(self)
        for name in ('OT-SRV01/prepare_userdata.py','OT-SRV01/register_connection.py',
                     'OT-SRV01/OT-SRV01_userdata.yaml','OT-SRV01/connections.json',
                     'SONIC/big_network.py','SONIC/guest_config.py','SONIC/switch_ports.py','SONIC/port-plan.json'):
            self.write(name,'# validation fixture\n')
        for name in ('OT-SRV01/lan3.py','MOBILE/network.py'):
            self.write(name,f"from pathlib import Path\nwith Path('events').open('a') as f: f.write('{name}\\n')\n")
        self.write('OPNSENSE/OPNSENSE_installer.sh',
                   '#!/bin/bash\nprintf "mobile=%s ot=%s\\n" "$CYBERLAB_MOBILE_ENABLED" "$CYBERLAB_OT_ENABLED" >> events\n')
        with patch.dict(os.environ,CYBERLAB_MOBILE_ENABLED='1'):
            result=fixture.ForegroundAndWorkerTests.deploy(self,selected=False)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        events=(self.root/'events').read_text().splitlines()
        self.assertIn('mobile=1 ot=1',events)
        self.assertLess(events.index('OT-SRV01/lan3.py'),events.index('MOBILE/network.py'))
        self.assertLess(events.index('MOBILE/network.py'),events.index('mobile=1 ot=1'))
        self.assertFalse(any('ANDROID01_installer' in line for line in events))


if __name__=='__main__':unittest.main()

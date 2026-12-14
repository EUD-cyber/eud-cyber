"""Exercise the complete menu/host plan and serial protocol without real VMs."""
import copy
import gzip
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'SONIC'))
import installer_menu as menu
import single_vm_install as single
import guest_config
import serial_bootstrap

spec = importlib.util.spec_from_file_location('sonic_install', ROOT / 'SONIC/install.py')
install = importlib.util.module_from_spec(spec)
spec.loader.exec_module(install)
from test_installer_menu import FAKE_CURSES, Screen


class SonicTests(unittest.TestCase):
    def args(self):
        return types.SimpleNamespace(lab=1, lan=1, vmid=1901, cores=4, memory=4096, disk='16G', ports=20)

    def test_single_menu_dispatches_sonic_without_adding_big_mini_component(self):
        profiles = {p: menu.hardware(ROOT, p, {}) for p in ('Big', 'Mini')}
        view = menu.Menu(profiles)
        with patch.dict(sys.modules, {'curses': FAKE_CURSES}):
            view.handle(ord('s'))
            view.vm_cursor = len(menu.VMS)
            screen = Screen(size=(24, 76))
            view.draw(screen)
            self.assertIn('SONiC switch (20 ports)', screen.lines[5 + len(menu.VMS)])
            choice = view.handle(10)
        self.assertEqual(choice['vm'], 'SONIC')
        vm, row, env = single.single_environment(choice, profiles, {'SONIC_CPU': '3', 'LVM': 'local-lvm'})
        self.assertEqual((vm[3], row['cpu'], env['SONIC_CPU']), ('SONIC/SONIC_installer.sh', 4, '4'))
        self.assertNotIn('SONIC', menu.OPTIONS)
        self.assertFalse(any(r['tag'] == 'SONIC' for r in profiles['Big']['rows']))
        with self.assertRaises(ValueError):
            single.check_lab_vm(vm, 17, env, run=Mock())
        run = Mock()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'SONIC').mkdir()
            (root / vm[3]).write_text('exit 0\n')
            single.execute_lab_vm(vm, 1, env, root=root, run=run)
        self.assertEqual(run.call_args.args[0][-2:], [str(root / vm[3]), '1'])

    def test_factory_config_cleanup_preserves_platform_and_creates_access_vlan_100(self):
        config = {'DEVICE_METADATA': {'localhost': {'hwsku': 'Force10-S6000', 'bgp_asn': '65100'}},
                  'PORT': {f'Ethernet{n}': {'lanes': str(n), 'mode': 'routed'} for n in range(0,128,4)},
                  'BUFFER_POOL': {'ingress_lossless_pool': {'size': '100'}},
                  'INTERFACE': {'Ethernet0|10.0.0.0/31': {}}, 'BGP_NEIGHBOR': {'10.0.0.1': {}},
                  'VLAN': {'Vlan101': {}}, 'VLAN_MEMBER': {'Vlan101|Ethernet0': {}},
                  'LOOPBACK_INTERFACE': {'Loopback0|10.1.0.1/32': {}}, 'DEVICE_NEIGHBOR': {'Ethernet0': {}},
                  'MGMT_INTERFACE': {'eth0|192.0.2.1/24': {'gwaddr': '192.0.2.254'}}}
        original = copy.deepcopy(config)
        result = guest_config.clean_config(config)
        self.assertEqual(config, original)
        self.assertEqual(result['BUFFER_POOL'], config['BUFFER_POOL'])
        self.assertEqual(result['MGMT_INTERFACE'], {'eth0|172.20.0.201/24': {}})
        self.assertEqual(len(result['PORT']), 32)
        self.assertTrue(all(p['mode'] == 'access' for p in result['PORT'].values()))
        self.assertEqual(sum(p['admin_status'] == 'up' for p in result['PORT'].values()), 20)
        self.assertFalse(set(result) & {'INTERFACE', 'BGP_NEIGHBOR', 'LOOPBACK_INTERFACE'})
        self.assertEqual(result['VLAN'], {f'Vlan{v}': {'vlanid': str(v)} for v in (100,200,300,400)})
        self.assertEqual(len(result['VLAN_MEMBER']), 20)
        self.assertTrue(all(v == {'tagging_mode': 'untagged'} for v in result['VLAN_MEMBER'].values()))
        self.assertEqual(guest_config.clean_config(result), result)
        config['DEVICE_METADATA']['localhost']['hwsku'] = 'another-hwsku'
        with self.assertRaises(ValueError): guest_config.clean_config(config)

    def test_azure_url_pins_build_revision_and_downloads_only_the_image(self):
        build = {'result': 'succeeded', 'sourceBranch': 'refs/heads/202605', 'sourceVersion': install.REVISION,
                 'definition': {'name': 'Azure.sonic-buildimage.official.vs'}}
        artifact = {'value': [{'name': 'sonic-buildimage.vs', 'resource': {
            'downloadUrl': 'https://example.test/content?format=zip'}}]}
        fetch = Mock(side_effect=[build, artifact])
        url = install.azure_url(fetch)
        self.assertTrue(url.endswith('format=file&subPath=%2Ftarget%2Fsonic-vs.img.gz'))
        self.assertIn('/1293322?', fetch.call_args_list[0].args[0])
        build['sourceVersion'] = 'changed'
        with self.assertRaises(ValueError): install.azure_url(Mock(return_value=build))

    def test_first_boot_waits_for_metadata_and_all_ports_before_cleanup(self):
        ready = {'DEVICE_METADATA': {'localhost': {'hwsku': 'Force10-S6000'}},
                 'PORT': {name: {} for name in guest_config.EXPECTED_PORTS}}
        partial = copy.deepcopy(ready)
        partial['PORT'].pop('Ethernet124')
        outputs = [json.dumps({}), json.dumps(partial), json.dumps(ready)]
        with patch.object(guest_config.subprocess, 'check_output', side_effect=outputs) as read, patch.object(guest_config.time, 'sleep') as sleep:
            self.assertEqual(guest_config.wait_for_config(), ready)
            self.assertEqual(read.call_count, 3)
            self.assertEqual(sleep.call_count, 2)
        with patch.object(guest_config.subprocess, 'check_output', return_value='{}'), patch.object(guest_config.time, 'monotonic', side_effect=[0,301]):
            with self.assertRaisesRegex(RuntimeError, 'HwSKU=None, ports=0/32'):
                guest_config.wait_for_config()
        ready['DEVICE_METADATA']['localhost']['hwsku'] = 'another-hwsku'
        with patch.object(guest_config.subprocess, 'check_output', return_value=json.dumps(ready)), patch.object(guest_config.time, 'sleep') as sleep:
            with self.assertRaisesRegex(ValueError, 'another-hwsku'):
                guest_config.wait_for_config()
            sleep.assert_not_called()

    def test_reload_retries_only_the_known_first_boot_guards(self):
        results = [types.SimpleNamespace(returncode=1, stdout=message+'\n') for message in guest_config.RELOAD_NOT_READY]
        results.append(types.SimpleNamespace(returncode=0, stdout='Reload complete\n'))
        with patch.object(guest_config.subprocess, 'run', side_effect=results) as run, patch.object(guest_config.time, 'sleep') as sleep:
            guest_config.reload_config()
            self.assertEqual(run.call_count, 3)
            self.assertEqual(sleep.call_count, 2)
            for call in run.call_args_list:
                self.assertEqual(call.args[0], ['config','reload','-y'])
        bad = types.SimpleNamespace(returncode=1, stdout='Invalid configuration: PORT table\n')
        with patch.object(guest_config.subprocess, 'run', return_value=bad) as run, patch.object(guest_config.time, 'sleep') as sleep:
            with self.assertRaisesRegex(RuntimeError, 'Invalid configuration: PORT table'):
                guest_config.reload_config()
            run.assert_called_once()
            sleep.assert_not_called()
        not_ready = types.SimpleNamespace(returncode=1, stdout=guest_config.RELOAD_NOT_READY[1]+'\n')
        with patch.object(guest_config.subprocess, 'run', return_value=not_ready), patch.object(guest_config.time, 'monotonic', side_effect=[0,301]):
            with self.assertRaisesRegex(RuntimeError, 'not ready within 300s'):
                guest_config.reload_config()

    def test_reload_waits_for_busy_lock_then_existing_boot_guards(self):
        for suffix in ('', '.'):
            with self.subTest(suffix=suffix):
                results = [types.SimpleNamespace(returncode=1, stdout=guest_config.RELOAD_LOCK_BUSY+suffix+'\n'),
                           types.SimpleNamespace(returncode=1, stdout=guest_config.RELOAD_NOT_READY[1]+'\n'),
                           types.SimpleNamespace(returncode=0, stdout='Reload complete\n')]
                with patch.object(guest_config.subprocess, 'run', side_effect=results) as run, patch.object(guest_config.time, 'sleep') as sleep:
                    guest_config.reload_config()
                    self.assertEqual(run.call_count, 3)
                    self.assertEqual(sleep.call_args_list, [unittest.mock.call(5), unittest.mock.call(5)])
                    for call in run.call_args_list:
                        self.assertEqual(call.args[0], ['config', 'reload', '-y'])

    def test_reload_busy_lock_has_a_bounded_wait(self):
        busy = types.SimpleNamespace(returncode=1, stdout=guest_config.RELOAD_LOCK_BUSY+'\n')
        with patch.object(guest_config.subprocess, 'run', return_value=busy) as run, patch.object(guest_config.time, 'sleep') as sleep, patch.object(guest_config.time, 'monotonic', side_effect=[0, 0, 301]):
            with self.assertRaisesRegex(RuntimeError, r'not ready within 300s: Failed to acquire lock on /etc/sonic/reload.lock'):
                guest_config.reload_config()
            self.assertEqual(run.call_count, 2)
            sleep.assert_called_once_with(5)

    def test_reload_does_not_retry_other_lock_or_configuration_failures(self):
        for code, output in [
                (2, guest_config.RELOAD_LOCK_BUSY),
                (1, 'Permission denied: /etc/sonic/reload.lock'),
                (1, 'Failed to acquire lock on /etc/sonic/another.lock'),
                (1, 'Reload started\n'+guest_config.RELOAD_LOCK_BUSY),
                (1, 'Error: '+guest_config.RELOAD_LOCK_BUSY),
                (1, 'Invalid configuration: PORT table')]:
            with self.subTest(code=code, output=output):
                failed = types.SimpleNamespace(returncode=code, stdout=output+'\n')
                with patch.object(guest_config.subprocess, 'run', return_value=failed) as run, patch.object(guest_config.time, 'sleep') as sleep:
                    with self.assertRaisesRegex(RuntimeError, 'config reload failed'):
                        guest_config.reload_config()
                    run.assert_called_once()
                    sleep.assert_not_called()

    def test_local_gzip_cache_is_verified_and_corruption_stops_reuse(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(install, 'CACHE', Path(tmp) / 'cache'):
            source = Path(tmp) / 'sonic.img.gz'
            with gzip.open(source, 'wb') as f: f.write(b'raw-test-image')
            info = json.dumps({'format': 'raw', 'virtual-size': 16*1024**3})
            with patch.dict('os.environ', {'SONIC_IMAGE': str(source), 'SONIC_IMAGE_SHA256': install.digest(source)}, clear=True), patch.object(install, 'command', return_value=info):
                target = install.image()
            self.assertEqual(target.read_bytes(), b'raw-test-image')
            with patch.dict('os.environ', {}, clear=True):
                self.assertEqual(install.image(), target)
                target.write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError, 'checksum'): install.image()

    def test_full_host_order_and_download_failure_never_creates_vm(self):
        def commands(*args):
            if args[:2] == ('qemu-img', 'info'): return json.dumps({'virtual-size': 16*1024**3})
            if args[:2] == ('qm', 'config'): return 'unused0: local-lvm:vm-1901-disk-0\n'
            return ''
        with patch.object(install, 'preflight', return_value='local-lvm'), patch.object(install, 'image', return_value=Path('image')), patch.object(install, 'command', side_effect=commands) as run, patch.object(install.subprocess, 'run') as helper, patch.object(install, 'provision') as bootstrap, patch.object(install, 'save_topology'):
            install.install(self.args())
            calls = [c.args for c in run.call_args_list]
            self.assertLess(next(i for i,c in enumerate(calls) if c[:2] == ('qm','create')),
                            next(i for i,c in enumerate(calls) if c[:2] == ('qm','start')))
            self.assertIn('e1000e,bridge=lab1_oobm,firewall=0', calls[1])
            helpers = [call.args[0] for call in helper.call_args_list]
            self.assertIn('--ports', helpers[0])
            self.assertEqual(helpers[1][-5:], ['prepare-switch', '--lab', '1', '--vmid', '1901'])
            self.assertEqual(helpers[2][-3:], ['install-control', '--lab', '1'])
            bootstrap.assert_called_once_with(1901)
            self.assertEqual(calls[-1], ('qm', 'set', 1901, '--onboot', 1))
        with patch.object(install, 'preflight', return_value='local-lvm'), patch.object(install, 'image', side_effect=OSError('download failed')), patch.object(install, 'command') as run:
            with self.assertRaises(OSError): install.install(self.args())
            run.assert_not_called()

    def test_full_selection_reaches_serial_but_single_ignores_inherited_selection(self):
        def commands(*args):
            if args[:2]==('qemu-img','info'):return json.dumps({'virtual-size':16*1024**3})
            if args[:2]==('qm','config'):return 'unused0: local-lvm:vm-1901-disk-0\n'
            return ''
        for selected in (None,'OPNSENSE,GUACVM,KALI01,VULNSRV01,WAZUH,SONIC'):
            args=self.args();args.components=selected
            with patch.dict('os.environ',{'GUACVM_COMPONENTS':'WAZUH'}), \
                 patch.object(install,'preflight',return_value='local-lvm'),patch.object(install,'image',return_value=Path('image')), \
                 patch.object(install,'command',side_effect=commands),patch.object(install.subprocess,'run'), \
                 patch.object(install,'save_topology'),patch.object(install,'provision') as bootstrap:
                install.install(args)
            if selected:bootstrap.assert_called_once_with(1901,1,'172.20.0.201',components=selected)
            else:bootstrap.assert_called_once_with(1901)

    def test_primary_switch_control_finishes_before_readiness_without_a_guac_vm(self):
        import subprocess
        for fail in (False,True):
            events=[]
            def command(*args):
                events.append(('host',args))
                if args[:2]==('qemu-img','info'):return json.dumps({'virtual-size':16*1024**3})
                if args[:2]==('qm','config'):return 'unused0: local-lvm:vm-1901-disk-0\n'
                return ''
            def helper(argv,**kwargs):
                if 'install-control' in argv:
                    events.append(('control',None))
                    if fail:raise subprocess.CalledProcessError(1,argv)
            with patch.object(install,'preflight',return_value='local-lvm'),patch.object(install,'image',return_value=Path('image')), \
                 patch.object(install,'command',side_effect=command),patch.object(install.subprocess,'run',side_effect=helper), \
                 patch.object(install,'provision',side_effect=lambda *a:events.append(('boot',None))), \
                 patch.object(install,'save_topology',side_effect=lambda a,s,ready:events.append(('ready',ready))):
                if fail:
                    with self.assertRaises(subprocess.CalledProcessError):install.install(self.args())
                    self.assertNotIn(('ready',True),events)
                    self.assertNotIn(('host',('qm','set',1901,'--onboot',1)),events)
                else:
                    install.install(self.args())
                    self.assertLess(events.index(('boot',None)),events.index(('control',None)))
                    self.assertLess(events.index(('control',None)),events.index(('ready',True)))

    def test_preflight_refuses_duplicate_vmid_and_other_labs(self):
        with patch.object(install, 'command', return_value='[{"vmid":1901,"name":"lab1-sonicsw01"}]') as run:
            with self.assertRaisesRegex(ValueError, 'already exists'): install.preflight(self.args())
            self.assertEqual(run.call_count, 1)
        args = self.args();args.lab=17
        with patch.object(install, 'command') as run:
            with self.assertRaises(ValueError): install.preflight(args)
            run.assert_not_called()

    def test_all_three_single_choices_keep_manual_wiring_and_fit_the_menu(self):
        profiles = {p: menu.hardware(ROOT, p, {}) for p in ('Big', 'Mini')}
        for offset, tag in enumerate(('SONIC',)):
            view = menu.Menu(profiles)
            with patch.dict(sys.modules, {'curses': FAKE_CURSES}):
                view.handle(ord('s'))
                view.vm_cursor = len(menu.VMS) + offset
                screen = Screen(size=(24,76))
                view.draw(screen)
                self.assertIn('SONiC switch (20 ports)', screen.lines[5+view.vm_cursor])
                choice = view.handle(10)
            self.assertEqual(choice['vm'], tag)
            vm, row, env = single.single_environment(choice, profiles, {'SONIC_CPU':'3'})
            self.assertEqual(row['tag'], tag)
            self.assertEqual(row['cpu'], 4)
            self.assertEqual(vm[1], 'SONIC')
            self.assertNotIn(tag, menu.OPTIONS)

    def test_three_guest_profiles_have_distinct_vlan_hostname_and_oobm(self):
        original = {'DEVICE_METADATA': {'localhost': {'hwsku':'Force10-S6000'}},
                    'PORT': {name: {} for name in guest_config.EXPECTED_PORTS}}
        for lan, address, vlan in ((1,'172.20.0.201',100),(2,'172.20.0.202',200),(3,'172.20.0.203',300)):
            config = guest_config.clean_config(original, lan, address)
            self.assertEqual(config['DEVICE_METADATA']['localhost']['hostname'], f'SW-LAN{lan}')
            self.assertEqual(config['MGMT_INTERFACE'], {f'eth0|{address}/24':{}})
            self.assertEqual(config['VLAN'], {f'Vlan{v}':{'vlanid':str(v)} for v in (100,200,300,400)})
            self.assertEqual(len(config['VLAN_MEMBER']),20)
            self.assertEqual(guest_config.clean_config(config,lan,address),config)
        with self.assertRaises(ValueError): guest_config.clean_config(original,4)

    def test_switch_allocator_checks_all_ids_and_exhaustion(self):
        self.assertEqual(install.allocate_vmid([]),1901)
        self.assertEqual(install.allocate_vmid([{'vmid':1901},{'vmid':1903},{'vmid':1000}]),1902)
        self.assertEqual(install.allocate_vmid([{'vmid':2901}],2),2902)
        with self.assertRaisesRegex(ValueError,'No free switch VMID'):
            install.allocate_vmid([{'vmid':n} for n in range(1901,2000)])

    def test_preflight_rechecks_free_id_after_download_without_renaming_the_switch_role(self):
        inventories = iter([[{'vmid':1901,'name':'lab1-sonicsw01'}],
                            [{'vmid':1901,'name':'lab1-sonicsw01'}, {'vmid':1902,'name':'unrelated'}]])
        args=self.args();args.lan=2;args.management_ip='172.20.0.202'
        def commands(*values):
            if values[:2] == ('pvesh','get'): return json.dumps(next(inventories))
            if values[:2] == ('pvesm','status'): return 'Name Type Status\nlocal-lvm lvmthin active\n'
            if values[:2] == ('qemu-img','info'): return json.dumps({'virtual-size':16*1024**3})
            if values[:2] == ('qm','config'): return f'unused0: local-lvm:vm-{args.vmid}-disk-0\n'
            return ''
        with tempfile.TemporaryDirectory() as tmp, patch.object(install,'STATE',Path(tmp)), patch.dict('os.environ',{'LVM':'local-lvm'}), patch.object(install,'command',side_effect=commands) as run, patch.object(install,'image',return_value=Path('image')), patch.object(install.subprocess,'run'), patch.object(install,'provision') as bootstrap, patch.object(install,'save_topology'):
            install.install(args)
            create=next(call.args for call in run.call_args_list if call.args[:2]==('qm','create'))
            self.assertEqual(create[2],1903)
            self.assertIn('lab1-sonicsw02',create)
            bootstrap.assert_called_once_with(1903,2,'172.20.0.202')

    def test_cable_owner_is_reused_only_when_its_vmid_is_free(self):
        def commands(*values):
            if values[:2] == ('pvesh','get'): return json.dumps([{'vmid':1901,'name':'lab1-sonicsw01'}])
            if values[:2] == ('pvesm','status'): return 'Name Type Status\nlocal-lvm lvmthin active\n'
            return ''
        with tempfile.TemporaryDirectory() as tmp, patch.object(install,'STATE',Path(tmp)), patch.object(install,'command',side_effect=commands), patch.dict('os.environ',{'LVM':'local-lvm'}):
            path=Path(tmp)/'SW_LAN2.json'
            state=dict(name='SW_LAN2',port_naming='sonic',ports=8,switch_vmid=1904)
            path.write_text(json.dumps(state))
            args=self.args();args.lan=2;args.management_ip='172.20.0.202'
            install.preflight(args)
            self.assertEqual(args.vmid,1904)
            state['switch_vmid']=1901;path.write_text(json.dumps(state))
            with self.assertRaisesRegex(ValueError,'occupied VMID 1901'): install.preflight(args)

    def test_single_lan2_and_lan3_never_pass_endpoint_connections(self):
        for lan in (2,3):
            args = self.args();args.lan=lan;args.vmid=1900+lan;args.management_ip=f'172.20.0.{200+lan}'
            def commands(*values):
                if values[:2] == ('qemu-img','info'): return json.dumps({'virtual-size':16*1024**3})
                if values[:2] == ('qm','config'): return f'unused0: local-lvm:vm-{args.vmid}-disk-0\n'
                return ''
            with patch.object(install,'preflight',return_value='local-lvm'), patch.object(install,'image',return_value=Path('image')), patch.object(install,'command',side_effect=commands) as run, patch.object(install.subprocess,'run') as helper, patch.object(install,'provision') as bootstrap, patch.object(install,'save_topology'):
                install.install(args)
                bootstrap.assert_called_once_with(args.vmid,lan,args.management_ip)
                create=next(call.args for call in run.call_args_list if call.args[:2]==('qm','create'))
                self.assertEqual(create[2],args.vmid)
                self.assertIn(f'lab1-sonicsw{lan:02}',create)
                argv=helper.call_args.args[0]
                self.assertFalse(any('install-control' in call.args[0] for call in helper.call_args_list))
                self.assertIn(f'SW_LAN{lan}',argv)
                self.assertIn(f'lab1_lan{lan}',argv)
                self.assertNotIn('--connect',argv)

    def test_serial_run_waits_for_status_not_echo_and_reports_failure(self):
        console = serial_bootstrap.Console.__new__(serial_bootstrap.Console)
        console.socket = Mock()
        console.buffer = b''
        marker = types.SimpleNamespace(hex='testmarker')
        console.socket.recv.side_effect = [b"echo CYBERLAB_testmarker:%s\r\n", b'CYBERLAB_testmarker:0\r\n']
        with patch.object(serial_bootstrap.uuid, 'uuid4', return_value=marker):
            console.run('true')
            self.assertEqual(console.socket.recv.call_count, 2)
            console.socket.recv.side_effect = [b'CYBERLAB_testmarker:1\r\n']
            with self.assertRaisesRegex(RuntimeError, 'command failed'): console.run('false')
            console.socket.recv.side_effect = [b'CYBERLAB_SONIC_ERROR: RuntimeError: ConfigDB did not become ready\r\nCYBERLAB_testmarker:1\r\n']
            with self.assertRaisesRegex(RuntimeError, 'RuntimeError: ConfigDB did not become ready'):
                console.run('false', label='VLAN configuration')

    def test_serial_bootstrap_handles_sudo_password_and_bounded_payload_lines(self):
        class SerialPeer:
            def __init__(self):
                self.phase = 'login'
                self.pending = b''
                self.sent = []
            def settimeout(self, value): pass
            def connect(self, path): pass
            def close(self): pass
            def sendall(self, value):
                self.sent.append(value)
                if self.phase == 'login':
                    self.pending = b'sonic login: ';self.phase = 'user'
                elif self.phase == 'user':
                    self.pending = b'Password: ';self.phase = 'password'
                elif self.phase == 'password':
                    self.pending = b'admin@sonic:~$ ';self.phase = 'sudo'
                elif self.phase == 'sudo':
                    self.pending = b'CYBERLAB_SUDO:';self.phase = 'sudo-password'
                elif self.phase == 'sudo-password':
                    self.pending = b'root@sonic:/home/admin# ';self.phase = 'commands'
                else:
                    import re
                    marker = re.search(rb'CYBERLAB_[a-f0-9]+', value)[0]
                    self.pending = value + b'\r\n'
                    if b'python3 /var/lib/cyberlab/guest-config.py' in value:
                        self.pending += b'CYBERLAB_SONIC_READY\r\n'
                    self.pending += marker + b':0\r\nroot@sonic:/home/admin# '
            def recv(self, size):
                value, self.pending = self.pending[:17], self.pending[17:]
                if not value: raise AssertionError('Unexpected serial read')
                return value
        peer = SerialPeer()
        with patch.object(serial_bootstrap.socket, 'AF_UNIX', 1, create=True), patch.object(serial_bootstrap.socket, 'socket', return_value=peer):
            serial_bootstrap.provision(1901)
        self.assertTrue(all(len(line) < 4096 for line in peer.sent))
        self.assertEqual(peer.sent.count(b'YourPaSsWoRd\n'), 2)
        self.assertTrue(any(b'base64 -d' in line for line in peer.sent))
        self.assertFalse(any(b'--components' in line for line in peer.sent))
        peer=SerialPeer()
        with patch.object(serial_bootstrap.socket,'AF_UNIX',1,create=True),patch.object(serial_bootstrap.socket,'socket',return_value=peer):
            serial_bootstrap.provision(1901,components='OPNSENSE,KALI01,WAZUH')
        self.assertTrue(any(b'--components OPNSENSE,KALI01,WAZUH' in line for line in peer.sent))

    def test_connection_profile_is_ready_for_generic_guacamole_catalog(self):
        sys.path.insert(0, str(ROOT / 'GUACVM/topology-api'))
        from install_catalog import connections
        profile = json.loads((ROOT / 'SONIC/connections.json').read_text())
        result = connections(dict(version=1, lab=1, components=['SONIC'], profiles=[profile]))
        self.assertEqual((result[0]['body']['host'], result[0]['body']['protocol']), ('172.20.0.201','ssh'))


if __name__ == '__main__': unittest.main()

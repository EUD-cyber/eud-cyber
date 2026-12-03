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
        return types.SimpleNamespace(lab=1, cores=2, memory=4096, disk='16G', ports=8)

    def test_single_menu_dispatches_sonic_without_adding_big_mini_component(self):
        profiles = {p: menu.hardware(ROOT, p, {}) for p in ('Big', 'Mini')}
        view = menu.Menu(profiles)
        with patch.dict(sys.modules, {'curses': FAKE_CURSES}):
            view.handle(ord('s'))
            view.vm_cursor = len(menu.SINGLE_VMS) - 1
            screen = Screen(size=(24, 76))
            view.draw(screen)
            self.assertIn('SONiC LAN1', screen.lines[16])
            choice = view.handle(10)
        self.assertEqual(choice['vm'], 'SONIC')
        vm, row, env = single.single_environment(choice, profiles, {'SONIC_CPU': '3', 'LVM': 'local-lvm'})
        self.assertEqual((vm[3], row['cpu'], env['SONIC_CPU']), ('SONIC/SONIC_installer.sh', 3, '3'))
        self.assertNotIn('SONIC', menu.OPTIONS)
        self.assertFalse(any(r['tag'] == 'SONIC' for r in profiles['Big']['rows']))
        with self.assertRaises(ValueError):
            single.check_lab_vm(vm, 2, env, run=Mock())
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
        self.assertTrue(all(p['mode'] == 'access' and p['admin_status'] == 'up' for p in result['PORT'].values()))
        self.assertFalse(set(result) & {'INTERFACE', 'BGP_NEIGHBOR', 'LOOPBACK_INTERFACE'})
        self.assertEqual(result['VLAN'], {'Vlan100': {'vlanid': '100'}})
        self.assertEqual(len(result['VLAN_MEMBER']), 32)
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
        with patch.object(install, 'preflight', return_value='local-lvm'), patch.object(install, 'image', return_value=Path('image')), patch.object(install, 'command', side_effect=commands) as run, patch.object(install.subprocess, 'run') as helper, patch.object(install, 'provision') as bootstrap:
            install.install(self.args())
            calls = [c.args for c in run.call_args_list]
            self.assertLess(next(i for i,c in enumerate(calls) if c[:2] == ('qm','create')),
                            next(i for i,c in enumerate(calls) if c[:2] == ('qm','start')))
            self.assertIn('e1000,bridge=lab1_oobm,firewall=0', calls[1])
            self.assertIn('--ports', helper.call_args.args[0])
            bootstrap.assert_called_once_with(1901)
            self.assertEqual(calls[-1], ('qm', 'set', 1901, '--onboot', 1))
        with patch.object(install, 'preflight', return_value='local-lvm'), patch.object(install, 'image', side_effect=OSError('download failed')), patch.object(install, 'command') as run:
            with self.assertRaises(OSError): install.install(self.args())
            run.assert_not_called()

    def test_preflight_refuses_duplicate_vmid_and_other_labs(self):
        with patch.object(install, 'command', return_value='[{"vmid":1901,"name":"existing"}]') as run:
            with self.assertRaisesRegex(ValueError, 'already exists'): install.preflight(self.args())
            self.assertEqual(run.call_count, 1)
        args = self.args();args.lab=2
        with patch.object(install, 'command') as run:
            with self.assertRaises(ValueError): install.preflight(args)
            run.assert_not_called()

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

    def test_connection_profile_is_ready_for_generic_guacamole_catalog(self):
        sys.path.insert(0, str(ROOT / 'GUACVM/topology-api'))
        from install_catalog import connections
        profile = json.loads((ROOT / 'SONIC/connections.json').read_text())
        result = connections(dict(version=1, lab=1, components=['SONIC'], profiles=[profile]))
        self.assertEqual((result[0]['body']['host'], result[0]['body']['protocol']), ('172.20.0.201','ssh'))


if __name__ == '__main__': unittest.main()

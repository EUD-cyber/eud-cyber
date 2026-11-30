"""Offline appliance deployment and OVS isolation regression tests."""
import hashlib
import base64
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def module(name):
    spec = importlib.util.spec_from_file_location('securityonion_' + name, ROOT / 'SECURITYONION' / (name + '.py'))
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


deploy = module('deploy')
mirror = module('mirror')
health = module('health')


class ImageTests(unittest.TestCase):
    def test_checksum_and_manifest_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / 'image.vma.zst'
            archive.write_bytes(b'appliance fixture')
            manifest = Path(directory) / 'manifest.json'
            config = dict(schema=1, image_id='lab-so-001', version='3.4.0', backup=str(archive),
                          sha256=hashlib.sha256(archive.read_bytes()).hexdigest())
            manifest.write_text(json.dumps(config))
            self.assertEqual(deploy.image_config(manifest), config)
            archive.write_bytes(b'corrupt')
            with self.assertRaisesRegex(ValueError, 'checksum'):
                deploy.image_config(manifest)
            config['backup'] = 'relative.vma.zst'
            manifest.write_text(json.dumps(config))
            with self.assertRaisesRegex(ValueError, 'absolute'):
                deploy.image_config(manifest)

    def test_hardware_and_lab_conflicts(self):
        self.assertEqual(deploy.resources({}), ('8', '32768', '64G'))
        for env in ({'SECURITYONION_MEM': '8192'}, {'SECURITYONION_CPU': '2'},
                    {'SECURITYONION_HDD': '32G; touch bad'}):
            with self.assertRaises(ValueError):
                deploy.resources(env)
        for name in ('lab2-SECURITYONION', 'lab2-securityonion-old'):
            with self.assertRaisesRegex(ValueError, 'already exists'):
                deploy.allocate([dict(vmid=2000, name=name)], 2)
        self.assertEqual(deploy.allocate([dict(vmid=2000, name='lab2-Kali01'),
                                        dict(vmid=1000, name='lab1-SECURITYONION')], 2), 2001)

    def test_userdata_is_rendered_without_rewriting_image_identity(self):
        rendered = deploy.userdata(dict(image_id='so-001', version='3.4.0'))
        self.assertTrue(rendered.startswith('#cloud-config'))
        self.assertNotIn('__IMAGE_ID__', rendered)
        self.assertIn('securityonion-deployment.json', rendered)
        self.assertNotIn('path: /etc/cyberlab/securityonion-image.json', rendered)
        self.assertIn('preserve_hostname: true', rendered)
        with self.assertRaises(ValueError):
            deploy.userdata(dict(image_id='bad"value', version='3.4.0'))

    def test_guest_requires_completed_successful_result(self):
        for result in ({'exited': 0}, {'exited': 1, 'exitcode': 1}, {}):
            with patch.object(deploy, 'command', return_value=json.dumps(result)):
                with self.assertRaises(ValueError): deploy.guest(1000, 'health')

    def test_health_timeout_and_wrong_identity_never_succeed(self):
        config = dict(image_id='expected', version='3.4.0')
        with patch.object(deploy.time, 'monotonic', side_effect=[0, 1, 65]), \
             patch.object(deploy.time, 'sleep'), patch.object(deploy, 'guest', side_effect=ValueError('not ready')):
            with self.assertRaisesRegex(RuntimeError, 'no ready snapshot'):
                deploy.wait_health(1000, config, 60)
        with patch.object(deploy, 'guest', return_value=json.dumps(dict(schema=1, image_id='wrong', version='3.4.0'))):
            with self.assertRaisesRegex(RuntimeError, 'identity'):
                deploy.wait_health(1000, config, 60)

    def host(self, *, unhealthy=False, invalid_image=False):
        calls = []
        def command(*args, **kwargs):
            calls.append(args)
            if args[0] == 'pvesh': return '[]'
            if args[:2] == ('pvesm', 'status'):
                return '[{"storage":"local-lvm","active":1},{"storage":"local","active":1}]'
            if args[:2] == ('qm', 'config'):
                return 'scsi0: local-lvm:vm-1000-disk-0,size=200G\n' + ('net3: virtio,bridge=vmbr0\n' if invalid_image else '')
            return ''
        config = dict(backup='/image.vma.zst', image_id='so-001', version='3.4.0')
        with patch.object(deploy, 'image_config', return_value=config), \
             patch.object(deploy.shutil, 'which', return_value='/usr/bin/tool'), \
             patch.object(deploy.Path, 'exists', return_value=False), \
             patch.object(deploy, 'command', side_effect=command), \
             patch.object(deploy, 'write_userdata', return_value='local:snippets/test.yaml'), \
             patch.object(deploy, 'wait_health', side_effect=RuntimeError('unhealthy') if unhealthy else None), \
             patch.object(deploy, 'install_mirror_service') as service:
            if unhealthy or invalid_image:
                with self.assertRaises((RuntimeError, ValueError)): deploy.deploy(1, {})
                service.assert_not_called()
            else:
                deploy.deploy(1, {})
                service.assert_called_once_with(1, 1000)
        return calls

    def test_deployment_order_unique_nics_and_readiness_snapshot(self):
        calls = self.host()
        restored = next(c for c in calls if c[0] == 'qmrestore')
        self.assertIn('--unique', restored)
        settings = next(c for c in calls if c[:2] == ('qm', 'set'))
        for bridge in ('oobm', 'lan1', 'lan2'):
            self.assertTrue(any(f'bridge=lab1_{bridge}' in str(value) for value in settings))
        self.assertEqual(calls[-1][:3], ('qm', 'snapshot', 1000))
        self.assertTrue(any(c[0] == sys.executable and c[-1] == '--once' for c in calls))

    def test_bad_image_remains_stopped_and_unhealthy_vm_has_no_snapshot(self):
        calls = self.host(invalid_image=True)
        self.assertFalse(any(c[:2] == ('qm', 'start') for c in calls))
        calls = self.host(unhealthy=True)
        self.assertFalse(any(c[:2] == ('qm', 'snapshot') for c in calls))
        self.assertFalse(any('destroy' in c for c in calls))

class MirrorTests(unittest.TestCase):
    def setUp(self):
        self.identity = patch.object(mirror, 'valid_vm', return_value=True)
        self.identity.start()
        self.addCleanup(self.identity.stop)

    def test_deleted_or_reused_vmid_does_not_receive_traffic(self):
        with patch.object(mirror, 'valid_vm', return_value=False), \
             patch.object(mirror, 'named_mirrors', return_value=['owned']), patch.object(mirror, 'ovs') as ovs:
            self.assertFalse(mirror.reconcile(1, 1000))
        self.assertTrue(all('remove' in c.args and 'owned' in c.args for c in ovs.call_args_list))
        self.assertFalse(any('create' in c.args for c in ovs.call_args_list))

    def test_vm_identity_and_networks_are_checked(self):
        self.identity.stop()
        result = types.SimpleNamespace(stdout='name: lab1-SECURITYONION\nnet1: virtio,bridge=lab1_lan1\nnet2: virtio,bridge=lab1_lan2\n')
        with patch.object(mirror.subprocess, 'run', return_value=result):
            self.assertTrue(mirror.valid_vm(1, 1000))
            result.stdout = result.stdout.replace('lab1_lan2', 'lab2_lan2')
            self.assertFalse(mirror.valid_vm(1, 1000))
            result.stdout = result.stdout.replace('SECURITYONION', 'KALI01')
            self.assertFalse(mirror.valid_vm(1, 1000))

    def test_only_selected_lab_ports_and_additive_mirrors(self):
        calls = []
        def ovs(*args):
            calls.append(args)
            if args[0] == 'port-to-br': return 'lab2_lan' + args[1][-1]
            if args[0] == 'get': return 'port-uuid'
            return ''
        with patch.object(mirror, 'ovs', side_effect=ovs), patch.object(mirror, 'named_mirrors', return_value=[]):
            self.assertTrue(mirror.reconcile(2, 2001, required=True))
        changes = [c for c in calls if 'create' in c]
        self.assertEqual(len(changes), 2)
        self.assertTrue(all('select_all=true' in c for c in changes))
        self.assertTrue(all('add' in c and 'set' not in c and 'clear' not in c for c in changes))
        self.assertFalse(any('lab1' in str(c) or 'vmbr0' in str(c) for c in calls))

    def test_restart_recreates_mirror_and_preserves_others(self):
        calls = []
        def ovs(*args):
            calls.append(args)
            if args[0] == 'port-to-br': return 'lab1_lan' + args[1][-1]
            if args[:2] == ('get', 'Port'): return 'new-port'
            if args[-1] == 'output_port': return 'old-port'
            return 'true'
        with patch.object(mirror, 'ovs', side_effect=ovs), patch.object(mirror, 'named_mirrors', return_value=['owned-uuid']):
            mirror.reconcile(1, 1000, required=True)
        changes = [c for c in calls if 'create' in c]
        self.assertEqual(len(changes), 2)
        self.assertTrue(all('owned-uuid' in c and 'remove' in c for c in changes))
        self.assertFalse(any('clear' in c for c in calls))

    def test_unchanged_mirror_is_noop_and_missing_ports_fail_readiness(self):
        def ovs(*args):
            if args[0] == 'port-to-br': return 'lab1_lan' + args[1][-1]
            if args[-1] == 'select_all': return 'true'
            return 'same-port'
        with patch.object(mirror, 'ovs', side_effect=ovs) as run, patch.object(mirror, 'named_mirrors', return_value=['owned']):
            mirror.reconcile(1, 1000, required=True)
            self.assertFalse(any('create' in call.args or 'destroy' in call.args for call in run.call_args_list))
        with patch.object(mirror, 'ovs', side_effect=subprocess.CalledProcessError(1, 'ovs')), \
             patch.object(mirror, 'named_mirrors', return_value=[]):
            with self.assertRaisesRegex(RuntimeError, 'not ready'):
                mirror.reconcile(1, 1000, required=True)


class HealthTests(unittest.TestCase):
    def test_portal_update_is_idempotent_preserves_profiles_and_rejects_other_labs(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / 'installation-manifest.json'
            old = dict(version=1, lab=1, components=['GUACVM'], profiles=[dict(component='GUACVM', password='fixture')])
            profile = json.loads((ROOT / 'SECURITYONION/connections.json').read_text())
            encoded = base64.b64encode(json.dumps(profile).encode()).decode()
            manifest.write_text(json.dumps(old))
            fake_fcntl = types.SimpleNamespace(flock=Mock(), LOCK_EX=2)
            with patch.dict(sys.modules, fcntl=fake_fcntl), patch.object(os, 'fchmod', create=True), \
                 patch.object(sys, 'argv', ['update', encoded, '1', str(manifest)]):
                exec(deploy.PORTAL_UPDATE, {})
                first = manifest.read_text()
                exec(deploy.PORTAL_UPDATE, {})
                self.assertEqual(manifest.read_text(), first)
                result = json.loads(first)
                self.assertEqual(result['profiles'][0], old['profiles'][0])
                self.assertEqual(result['profiles'][1], profile)
                self.assertEqual(result['components'], ['GUACVM', 'SECURITYONION'])
            with patch.dict(sys.modules, fcntl=fake_fcntl), patch.object(sys, 'argv', ['update', encoded, '2', str(manifest)]):
                with self.assertRaisesRegex(RuntimeError, 'mismatch'):
                    exec(deploy.PORTAL_UPDATE, {})
                self.assertEqual(manifest.read_text(), first)

    def test_both_sensor_interfaces_version_and_service_health_are_required(self):
        devices = [dict(ifname='ens18', addr_info=[dict(local='172.20.0.30', prefixlen=24)]),
                   dict(ifname='ens19', addr_info=[]), dict(ifname='ens20', addr_info=[]),
                   dict(ifname='bond0', addr_info=[])]
        def read(path, *args, **kwargs):
            name = str(path).replace('\\', '/')
            if name.endswith('securityonion-image.json'): return '{"version":"3.4.0"}'
            if name.endswith('/etc/soversion'): return '3.4.0\n'
            return 'ens19 ens20'
        def run(*args):
            if args[0] == 'hostname': return 'so-lab\n'
            if args[:3] == ('ip', '-j', 'address'): return json.dumps(devices)
            if args[:3] == ('ip', '-j', 'route'):
                return '[{"gateway":"172.20.0.2","dev":"ens18"}]'
            return ''
        with patch.object(health.Path, 'read_text', read), patch.object(health.Path, 'is_file', return_value=True), \
             patch.object(health.Path, 'exists', return_value=False), patch.object(health, 'run', side_effect=run) as commands:
            health.main()
            self.assertTrue(any(c.args == ('/usr/sbin/so-status', '-q') for c in commands.call_args_list))
            devices[2]['addr_info'] = [dict(local='192.168.2.30', prefixlen=24)]
            with self.assertRaisesRegex(RuntimeError, 'no IPv4 or IPv6'):
                health.main()
        with patch.object(deploy, 'guest', return_value='') as guest:
            deploy.register_portal([dict(vmid=1001, name='lab1-GUACVM')], 1)
            self.assertEqual(guest.call_args.args[0], 1001)
            self.assertEqual(guest.call_args.args[3], deploy.PORTAL_UPDATE)


if __name__ == '__main__': unittest.main()

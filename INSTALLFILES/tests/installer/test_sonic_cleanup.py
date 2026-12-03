"""Cleanup ownership/foreign-use guards and exact VM/cable removal in fixtures."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2] / 'SONIC'
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('sonic_cleanup', ROOT / 'cleanup.py')
cleanup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cleanup)


class CleanupTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.p = cleanup.ports
        for key in ('INTERFACES', 'SNIPPETS', 'VM_CONFIGS', 'STATE'):
            scope = patch.object(self.p, key, self.root / key)
            scope.start();self.addCleanup(scope.stop)
        for path in (self.p.SNIPPETS, self.p.VM_CONFIGS, self.p.STATE): path.mkdir()
        self.names = ['SW_LAN1_Eth0', 'SW_LAN1_Eth4']
        self.base_network = 'auto vmbr0\niface vmbr0 inet static\n    address 10.134.71.100/24\n\nauto lab1_oobm\niface lab1_oobm inet manual\n    ovs_type OVSBridge\n'
        self.p.INTERFACES.write_text(self.p.visible_network(self.base_network, self.p.wiring('SW_LAN1',2)))
        self.state = self.p.STATE / 'SW_LAN1.json'
        self.state.write_text(json.dumps(dict(name='SW_LAN1', switch_vmid=1901, ports=2, port_naming='sonic')))
        self.vm = self.p.VM_CONFIGS / '1901.conf'
        self.vm.write_text('name: lab1-sonicsw01\nnet0: e1000=02:00:00:00:00:01,bridge=lab1_oobm\nnet1: e1000=02:00:00:00:00:02,bridge=SW_LAN1_Eth0\nvirtio0: local-lvm:vm-1901-disk-0,size=16G\n')
        self.calls = []
        self.running = True
        self.bridges = set(self.names)
        self.foreign_owner = False
        scope = patch.object(self.p, 'command', side_effect=self.command)
        scope.start();self.addCleanup(scope.stop)

    def command(self, *args, check=True):
        self.calls.append(args)
        response = SimpleNamespace(returncode=0, stdout='')
        if args[:2] == ('qm','config'): response.stdout=self.vm.read_text()
        elif args[:2] == ('qm','status'): response.stdout='status: running' if self.running else 'status: stopped'
        elif args[:2] == ('qm','shutdown'): self.running=False
        elif args[:2] == ('qm','destroy'): self.vm.unlink()
        elif args[:2] == ('pvesh','get'): response.stdout='[]'
        elif args[:2] == ('ovs-vsctl','br-exists'): response.returncode=0 if args[2] in self.bridges else 2
        elif args[:3] == ('ovs-vsctl','get','Bridge'): response.stdout='9999' if self.foreign_owner else '1901'
        elif args[:2] == ('ovs-vsctl','list-ports'): response.stdout='tap1901i1' if self.running else ''
        elif args[:3] == ('ovs-vsctl','--if-exists','del-br'): self.bridges.remove(args[3])
        else: raise AssertionError(args)
        return response

    def test_only_owned_vm_and_cables_removed_and_management_cache_preserved(self):
        cache = self.p.STATE / 'images';cache.mkdir()
        (cache / 'image').write_text('keep')
        work = cleanup.plan()
        self.assertTrue(self.vm.exists())  # Planning is read-only.
        self.assertFalse(any(c[:2] == ('qm','shutdown') for c in self.calls))
        cleanup.apply(work)
        self.assertFalse(self.vm.exists())
        self.assertFalse(self.bridges)
        self.assertFalse(self.state.exists())
        text = self.p.INTERFACES.read_text()
        self.assertIn(self.base_network, text)
        self.assertNotIn('SW_LAN1_Eth', text)
        self.assertEqual((cache / 'image').read_text(), 'keep')
        self.assertTrue(list((self.p.STATE / 'backups').glob('*/1901.conf')))
        self.assertEqual([c for c in self.calls if c[:2] == ('qm','destroy')], [('qm','destroy','1901','--purge','1')])

    def test_other_vm_and_snapshot_references_prevent_shutdown_or_deletion(self):
        for section in ('', '[old-snapshot]\n'):
            (self.p.VM_CONFIGS / '1000.conf').write_text(section + 'net0: virtio=02:00:00:00:00:03,bridge=SW_LAN1_Eth4\n')
            with self.assertRaisesRegex(self.p.PortError, '1000.conf'): cleanup.plan()
        self.assertFalse(any(c[:2] in (('qm','destroy'),('qm','shutdown')) for c in self.calls))

    def test_foreign_bridge_or_modified_host_interface_is_rejected(self):
        self.foreign_owner=True
        with self.assertRaisesRegex(self.p.PortError, 'not owned'): cleanup.plan()
        self.foreign_owner=False
        text=self.p.INTERFACES.read_text().replace('iface SW_LAN1_Eth0 inet manual', 'iface SW_LAN1_Eth0 inet static')
        self.p.INTERFACES.write_text(text)
        with self.assertRaisesRegex(self.p.PortError, 'inet manual'): cleanup.plan()
        self.assertTrue(self.vm.exists())

    def test_partial_cleanup_can_continue_when_vm_already_removed(self):
        self.vm.unlink();self.running=False
        self.bridges.remove('SW_LAN1_Eth0')
        cleanup.apply(cleanup.plan())
        self.assertFalse(self.bridges)
        self.assertFalse(self.state.exists())
        self.assertFalse(any(c[:2] == ('qm','destroy') for c in self.calls))


if __name__ == '__main__': unittest.main()

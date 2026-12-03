"""Exercise OVS cable plans and application with isolated Proxmox/OVS fixtures."""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[2] / 'SONIC/switch_ports.py'
spec = importlib.util.spec_from_file_location('switch_ports', SOURCE)
ports = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ports)


class PortTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for key, relative in [('INTERFACES','interfaces'), ('SNIPPETS','interfaces.d'),
                              ('VM_CONFIGS','vms'), ('STATE','state')]:
            replacement = self.root / relative
            scope = patch.object(ports, key, replacement); scope.start(); self.addCleanup(scope.stop)
        ports.VM_CONFIGS.mkdir()
        ports.INTERFACES.write_text('source /etc/network/interfaces.d/*\n')
        self.configs = {
            1901: {'net0':'e1000=02:00:00:00:00:01,bridge=lab1_oobm,firewall=0'},
            1005: {'net0':'virtio=02:00:00:00:00:02,bridge=lab1_lan1,firewall=1,mtu=1500',
                   'net1':'virtio=02:00:00:00:00:03,bridge=lab1_oobm'},
        }
        self.bridges = {}; self.calls = []; self.running = set(); self.fail_nic = None
        self.save_configs()
        scope = patch.object(ports, 'command', side_effect=self.command); scope.start(); self.addCleanup(scope.stop)
        self.args = argparse.Namespace(switch_vmid=1901, name='SW_LAN1', ports=2,
            management_bridge='lab1_oobm', source_bridge='lab1_lan1', connect=['2:1005:net0'], apply=False)

    def save_configs(self):
        for vmid, config in self.configs.items():
            (ports.VM_CONFIGS / f'{vmid}.conf').write_text(self.text(vmid))

    def text(self, vmid):
        return ''.join(f'{key}: {value}\n' for key, value in self.configs[vmid].items())

    def command(self, *args, check=True):
        self.calls.append(args)
        result = SimpleNamespace(returncode=0, stdout='')
        if args[:2] == ('qm', 'config'):
            result.stdout = self.text(int(args[2]))
        elif args[:2] == ('qm', 'status'):
            result.stdout = 'status: running' if int(args[2]) in self.running else 'status: stopped'
        elif args[:2] == ('qm', 'set'):
            vmid, nic, value = int(args[2]), args[3][2:], args[4]
            if self.fail_nic == nic:
                self.fail_nic = None
                raise subprocess.CalledProcessError(1, args)
            self.configs[vmid][nic] = value; self.save_configs()
        elif args[:2] == ('ovs-vsctl', 'br-exists'):
            result.returncode = 0 if args[2] in self.bridges else 2
        elif args[:2] == ('ovs-vsctl', 'get'):
            result.stdout = str(self.bridges[args[3]])
        elif args[:2] == ('ovs-vsctl', 'list-ports'):
            result.stdout = ''
        elif args[:3] == ('ovs-vsctl', '--may-exist', 'add-br'):
            self.bridges[args[3]] = 1901
        elif args[:3] != ('ip', 'link', 'set'):
            raise AssertionError(args)
        return result

    def test_names_and_s6000_mapping_and_interface_length(self):
        self.assertEqual(ports.wiring('SW_LAN1', 2), [
            (1,'SW_LAN1_port1','net1','Ethernet0'), (2,'SW_LAN1_port2','net2','Ethernet4')])
        for name, count in [('SW;bad',2), ('SW_LAN1',0), ('SW_LAN1',32), ('VeryLongSwitchName',2)]:
            with self.assertRaises(ports.PortError):
                ports.wiring(name, count)

    def test_dry_plan_preserves_oobm_mac_and_endpoint_options(self):
        work = ports.plan(self.args)
        self.assertEqual(work['edits'][-1], (1005,'net0',
            'virtio=02:00:00:00:00:02,bridge=SW_LAN1_port2,firewall=1,mtu=1500'))
        self.assertNotIn((1901,'net0'), [(vmid,nic) for vmid,nic,_ in work['edits']])
        self.assertFalse(any(call[:2] == ('qm','set') or call[0] == 'ip' for call in self.calls))
        self.assertFalse(ports.STATE.exists()); self.assertFalse(ports.SNIPPETS.exists())

    def test_apply_persistence_backups_and_repeat(self):
        original_mgmt = self.configs[1901]['net0']
        ports.apply(self.args, ports.plan(self.args))
        self.assertEqual(self.configs[1901]['net0'], original_mgmt)
        self.assertEqual(ports.bridge_of(self.configs[1901]['net2']), 'SW_LAN1_port2')
        self.assertEqual(self.configs[1005]['net1'], 'virtio=02:00:00:00:00:03,bridge=lab1_oobm')
        self.assertEqual((ports.SNIPPETS/'cyberlab-SW_LAN1.cfg').read_text(), ports.snippet(ports.wiring('SW_LAN1',2)))
        self.assertNotIn('address ', (ports.SNIPPETS/'cyberlab-SW_LAN1.cfg').read_text())
        self.assertTrue(list((ports.STATE/'backups').glob('*/1901.conf')))
        self.assertEqual(ports.plan(self.args)['edits'], [])

    def test_running_vm_and_foreign_bridge_fail_before_mutation(self):
        self.running.add(1901)
        with self.assertRaisesRegex(ports.PortError, 'Shut down VM'):
            ports.apply(self.args, ports.plan(self.args))
        self.assertFalse(ports.STATE.exists())
        self.bridges['SW_LAN1_port1'] = 9999
        with self.assertRaisesRegex(ports.PortError, 'not owned'):
            ports.plan(self.args)

    def test_management_duplicate_and_third_endpoint_rejected(self):
        for links in (['1:1005:net1'], ['1:1005:net0','2:1005:net0'], ['1:1901:net0']):
            self.args.connect = links
            with self.assertRaises(ports.PortError): ports.plan(self.args)
        self.args.connect = ['2:1005:net0']
        self.configs[1003] = {'net0':'virtio=02:00:00:00:00:04,bridge=SW_LAN1_port2'}
        self.save_configs()
        with self.assertRaisesRegex(ports.PortError, 'more than two'):
            ports.plan(self.args)
        self.assertFalse(ports.STATE.exists())

    def test_partial_apply_resumes_without_replacing_existing_nics(self):
        self.fail_nic = 'net2'
        with self.assertRaises(subprocess.CalledProcessError): ports.apply(self.args, ports.plan(self.args))
        existing = self.configs[1901]['net1']
        self.assertEqual(len(self.bridges),2)
        # A retry normally gets a later timestamp; avoid a same-second backup collision.
        with patch.object(ports, 'datetime') as clock:
            clock.now.return_value.strftime.return_value = 'retry'
            ports.apply(self.args, ports.plan(self.args))
        self.assertEqual(self.configs[1901]['net1'], existing)
        self.assertEqual(ports.plan(self.args)['edits'], [])

    def test_interrupted_expansion_and_shrink_guard(self):
        ports.apply(self.args, ports.plan(self.args))
        state = ports.STATE/'SW_LAN1.json'
        value = json.loads(state.read_text()); value.update(ports=4,previous_ports=2)
        state.write_text(json.dumps(value))  # Interrupted after ownership write, before snippet update.
        with self.assertRaisesRegex(ports.PortError, 'Reducing'):
            ports.plan(self.args)
        self.args.ports=4
        self.assertEqual(ports.plan(self.args)['state']['previous_ports'], 2)

    def test_edited_snippet_and_missing_source_are_rejected(self):
        ports.apply(self.args, ports.plan(self.args))
        (ports.SNIPPETS/'cyberlab-SW_LAN1.cfg').write_text('operator configuration')
        with self.assertRaisesRegex(ports.PortError, 'was edited'):
            ports.plan(self.args)
        (ports.SNIPPETS/'cyberlab-SW_LAN1.cfg').unlink()
        ports.INTERFACES.write_text('auto vmbr0\n')
        with self.assertRaisesRegex(ports.PortError, 'must source'):
            ports.plan(self.args)


if __name__ == '__main__':
    unittest.main()

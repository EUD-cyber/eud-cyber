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
        elif args[:3] == ('ovs-vsctl', '--if-exists', 'del-br'):
            self.bridges.pop(args[3], None)
        elif args[:3] != ('ip', 'link', 'set'):
            raise AssertionError(args)
        return result

    def test_names_and_s6000_mapping_and_interface_length(self):
        self.assertEqual(ports.wiring('SW_LAN1', 2), [
            (1,'SW_LAN1_Eth0','net1','Ethernet0'), (2,'SW_LAN1_Eth4','net2','Ethernet4')])
        for name, count in [('SW;bad',2), ('SW_LAN1',0), ('SW_LAN1',32), ('VeryLongSwitchName',2)]:
            with self.assertRaises(ports.PortError):
                ports.wiring(name, count)

    def test_dry_plan_preserves_oobm_mac_and_endpoint_options(self):
        work = ports.plan(self.args)
        self.assertEqual(work['edits'][-1], (1005,'net0',
            'virtio=02:00:00:00:00:02,bridge=SW_LAN1_Eth4,firewall=1,mtu=1500'))
        self.assertNotIn((1901,'net0'), [(vmid,nic) for vmid,nic,_ in work['edits']])
        self.assertFalse(any(call[:2] == ('qm','set') or call[0] == 'ip' for call in self.calls))
        self.assertFalse(ports.STATE.exists()); self.assertFalse(ports.SNIPPETS.exists())

    def test_all_twenty_new_data_nics_use_e1000e_without_altering_existing_endpoint_models(self):
        self.args.ports = 20
        work = ports.plan(self.args)
        created = {nic:value for vmid,nic,value in work['edits'] if vmid == 1901}
        self.assertEqual(set(created), {f'net{n}' for n in range(1,21)})
        for n in range(1,21):
            self.assertEqual(created[f'net{n}'], f'e1000e,bridge=SW_LAN1_Eth{4*(n-1)},firewall=0')
        self.assertIn((1005,'net0','virtio=02:00:00:00:00:02,bridge=SW_LAN1_Eth4,firewall=1,mtu=1500'), work['edits'])

    def test_apply_persistence_backups_and_repeat(self):
        original_mgmt = self.configs[1901]['net0']
        ports.apply(self.args, ports.plan(self.args))
        self.assertEqual(self.configs[1901]['net0'], original_mgmt)
        self.assertEqual(ports.bridge_of(self.configs[1901]['net2']), 'SW_LAN1_Eth4')
        self.assertEqual(self.configs[1005]['net1'], 'virtio=02:00:00:00:00:03,bridge=lab1_oobm')
        self.assertIn('iface SW_LAN1_Eth0 inet manual', ports.INTERFACES.read_text())
        self.assertIn('iface SW_LAN1_Eth4 inet manual', ports.INTERFACES.read_text())
        self.assertFalse((ports.SNIPPETS/'cyberlab-SW_LAN1.cfg').exists())
        self.assertTrue(list((ports.STATE/'backups').glob('*/1901.conf')))
        self.assertEqual(ports.plan(self.args)['edits'], [])

    def test_running_vm_and_foreign_bridge_fail_before_mutation(self):
        self.running.add(1901)
        with self.assertRaisesRegex(ports.PortError, 'Shut down VM'):
            ports.apply(self.args, ports.plan(self.args))
        self.assertFalse(ports.STATE.exists())
        self.bridges['SW_LAN1_Eth0'] = 9999
        with self.assertRaisesRegex(ports.PortError, 'not owned'):
            ports.plan(self.args)

    def test_management_duplicate_and_third_endpoint_rejected(self):
        for links in (['1:1005:net1'], ['1:1005:net0','2:1005:net0'], ['1:1901:net0']):
            self.args.connect = links
            with self.assertRaises(ports.PortError): ports.plan(self.args)
        self.args.connect = ['2:1005:net0']
        self.configs[1003] = {'net0':'virtio=02:00:00:00:00:04,bridge=SW_LAN1_Eth4'}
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
        self.assertIn('iface SW_LAN1_Eth12 inet manual', ports.plan(self.args)['network_text'])

    def test_edited_legacy_snippet_is_rejected(self):
        ports.apply(self.args, ports.plan(self.args))
        ports.SNIPPETS.mkdir()
        (ports.SNIPPETS/'cyberlab-SW_LAN1.cfg').write_text('operator configuration')
        with self.assertRaisesRegex(ports.PortError, 'was edited'):
            ports.plan(self.args)

    def test_legacy_cables_become_gui_visible_without_restarting_vms(self):
        original = 'auto vmbr0\niface vmbr0 inet static\n    address 10.134.71.100/24\n    gateway 10.134.71.1\n\nsource /etc/network/interfaces.d/*\n'
        ports.apply(self.args, ports.plan(self.args))
        ports.INTERFACES.write_text(original)
        ports.SNIPPETS.mkdir()
        legacy = ports.SNIPPETS/'cyberlab-SW_LAN1.cfg'
        legacy.write_text(ports.snippet(ports.wiring('SW_LAN1',2)))
        self.running = {1901,1005}
        work = ports.plan(self.args)
        self.assertEqual(work['edits'], [])
        ports.apply(self.args, work)
        text = ports.INTERFACES.read_text()
        self.assertTrue(text.startswith(original))
        self.assertEqual(text.count('iface SW_LAN1_Eth0 inet manual'), 1)
        self.assertFalse(legacy.exists())
        self.assertTrue(list((ports.STATE/'backups').glob('*/cyberlab-SW_LAN1.cfg')))
        self.assertTrue(list((ports.STATE/'backups').glob('*/interfaces')))
        self.assertEqual(ports.plan(self.args)['network_text'], text)

    def test_pending_network_and_conflicting_main_stanza_are_rejected(self):
        pending = ports.INTERFACES.with_name('interfaces.new')
        pending.write_text('pending operator network changes')
        with self.assertRaisesRegex(ports.PortError, 'pending network'):
            ports.plan(self.args)
        self.assertFalse(ports.STATE.exists())
        pending.unlink()
        ports.INTERFACES.write_text('iface SW_LAN1_Eth0 inet static\n    address 10.0.0.1/24\n')
        with self.assertRaisesRegex(ports.PortError, 'unmanaged'):
            ports.plan(self.args)

    def test_network_change_after_plan_does_not_get_overwritten(self):
        work = ports.plan(self.args)
        ports.INTERFACES.write_text('new operator configuration\n')
        with self.assertRaisesRegex(ports.PortError, 'changed after planning'):
            ports.apply(self.args, work)
        self.assertEqual(ports.INTERFACES.read_text(), 'new operator configuration\n')
        self.assertFalse(ports.STATE.exists())

    def ordinal_install(self):
        rows = ports.wiring('SW_LAN1',2,'ordinal')
        self.bridges = {row[1]:1901 for row in rows}
        self.configs[1901].update(net1='e1000=02:00:00:00:00:11,bridge=SW_LAN1_port1,firewall=0',
                                  net2='e1000=02:00:00:00:00:12,bridge=SW_LAN1_port2,firewall=0')
        self.configs[1005]['net0'] = ports.rebridge(self.configs[1005]['net0'],'SW_LAN1_port2')
        self.configs[1000] = {'net0':'virtio=02:00:00:00:00:20,bridge=SW_LAN1_port1,firewall=0',
                              'net3':'virtio=02:00:00:00:00:23,bridge=lab1_oobm'}
        self.save_configs()
        ports.STATE.mkdir()
        (ports.STATE/'SW_LAN1.json').write_text(json.dumps(dict(version=1,name='SW_LAN1',
                                                              switch_vmid=1901,ports=2,previous_ports=2)))
        ports.INTERFACES.write_text('source /etc/network/interfaces.d/*\n'+ports.snippet(rows))
        self.args.connect = []

    def test_rename_discovers_both_endpoint_vms_and_keeps_macs_and_oobm(self):
        self.ordinal_install()
        work = ports.plan(self.args)
        self.assertEqual(set(work['originals']), {1901,1000,1005})
        self.assertEqual(len(work['edits']),4)
        self.running.add(1000)
        with self.assertRaisesRegex(ports.PortError,'Shut down VM 1000'):
            ports.apply(self.args,work)
        self.assertEqual(set(self.bridges), {'SW_LAN1_port1','SW_LAN1_port2'})
        self.running.clear()
        ports.apply(self.args,work)
        self.assertEqual(set(self.bridges), {'SW_LAN1_Eth0','SW_LAN1_Eth4'})
        self.assertEqual(self.configs[1000]['net0'],'virtio=02:00:00:00:00:20,bridge=SW_LAN1_Eth0,firewall=0')
        self.assertEqual(self.configs[1901]['net1'],'e1000=02:00:00:00:00:11,bridge=SW_LAN1_Eth0,firewall=0')
        self.assertEqual(self.configs[1000]['net3'],'virtio=02:00:00:00:00:23,bridge=lab1_oobm')
        self.assertNotIn('SW_LAN1_port',ports.INTERFACES.read_text())
        self.assertEqual(ports.plan(self.args)['edits'],[])
        self.assertFalse(ports.plan(self.args)['renames'])

    def test_interrupted_rename_resumes_and_preserves_backup(self):
        self.ordinal_install()
        self.fail_nic='net2'
        with self.assertRaises(subprocess.CalledProcessError):
            ports.apply(self.args,ports.plan(self.args))
        self.assertEqual(json.loads((ports.STATE/'SW_LAN1.json').read_text())['legacy_port_naming'],'ordinal')
        ports.apply(self.args,ports.plan(self.args))
        self.assertEqual(set(self.bridges),{'SW_LAN1_Eth0','SW_LAN1_Eth4'})
        self.assertFalse(ports.plan(self.args)['renames'])
        self.assertTrue(list((ports.STATE/'backups').glob('*/1000.conf')))


if __name__ == '__main__':
    unittest.main()

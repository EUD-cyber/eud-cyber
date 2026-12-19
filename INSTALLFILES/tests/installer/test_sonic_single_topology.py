"""VLAN isolation, later endpoint installs, and independent extra switches."""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'SONIC'))
import guest_config
import big_network
import single_vm_install as single
import installer_menu as menu
import switch_ports
from test_sonic_install import install


class SingleTopologyTests(unittest.TestCase):
    def test_full_install_describes_only_selected_roles_and_preserves_wiring(self):
        factory={'DEVICE_METADATA':{'localhost':{'hwsku':'Force10-S6000'}},
                 'PORT':{p:{'description':'factory description'} for p in guest_config.EXPECTED_PORTS}}
        baseline=guest_config.clean_config(factory,capture=True)
        result=guest_config.clean_config(factory,capture=True,components='OPNSENSE,GUACVM,KALI01,VULNSRV01,SONIC,WAZUH,MRNOBODY')
        self.assertEqual(result['PORT']['Ethernet4']['description'],'KALI01 / net0')
        self.assertEqual(result['PORT']['Ethernet32']['description'],'WAZUH / net0')
        self.assertEqual(result['PORT']['Ethernet44']['description'],'MRNOBODY / net2')
        self.assertEqual(result['PORT']['Ethernet76']['description'],'MRNOBODY / net3')
        self.assertEqual(result['PORT']['Ethernet48']['description'],'OPNSENSE / net4')
        for port in ('Ethernet12','Ethernet20','Ethernet52'):
            self.assertNotIn('description',result['PORT'][port])
        self.assertEqual(baseline['VLAN_MEMBER'],result['VLAN_MEMBER'])
        self.assertEqual(result['PORT']['Ethernet80']['description'],'MIRROR - reserved for packet capture')
        self.assertNotIn('description',baseline['PORT']['Ethernet4'])
        self.assertEqual(factory['PORT']['Ethernet4']['description'],'factory description')
        for invalid in ('KALI01; reboot','WAZUH,UNKNOWN','KALI01,'):
            with self.assertRaises(ValueError):guest_config.parse_components(invalid)

    def test_port_plan_drives_both_endpoint_cables_and_untagged_membership(self):
        plan = guest_config.load_plan()
        factory = {'DEVICE_METADATA':{'localhost':{'hwsku':'Force10-S6000'}},
                   'PORT':{p:{} for p in guest_config.EXPECTED_PORTS}}
        config = guest_config.clean_config(factory)
        roles = set()
        for row in plan:
            membership = f'Vlan{row["vlan"]}|{row["ethernet"]}'
            self.assertEqual(config['VLAN_MEMBER'][membership], {'tagging_mode':'untagged'})
            self.assertEqual(sum(key.endswith('|'+row['ethernet']) for key in config['VLAN_MEMBER']),1)
            if row.get('role'):
                roles.add(row['role'])
                self.assertEqual(big_network.endpoint_bridges(1,row['role'])[row['variable']],
                                 'SW_LAN1_Eth'+row['ethernet'][8:])
        self.assertEqual(roles,set(big_network.ENDPOINTS))
        self.assertEqual([sum(row['vlan']==v and not row.get('role') for row in plan) for v in (100,200,300)], [3,2,0])
        self.assertEqual(len(config['VLAN_MEMBER']),20)
        self.assertTrue(all(port['mtu']=='9100' for port in config['PORT'].values()))
        self.assertFalse(config.get('VLAN_INTERFACE'))
        self.assertEqual(sum(p['admin_status']=='up' for p in config['PORT'].values()),20)

    def test_single_switch_prompt_defaults_or_validates_extra_management_ip(self):
        self.assertEqual(single.configure_switch(read=lambda prompt:'',write=lambda text:None),{'SONIC_PORTS':'20'})
        answers=iter(['2','not-an-ip','192.168.1.50','172.20.0.201','172.20.0.250'])
        messages=[]
        result=single.configure_switch(read=lambda prompt:next(answers),write=messages.append)
        self.assertEqual(result,{'SONIC_PORTS':'20','SONIC_NEW_SWITCH':'1','SONIC_MANAGEMENT_IP':'172.20.0.250'})
        self.assertEqual(len(messages),3)

    def test_single_switch_menu_flow_passes_default_or_extra_choice_to_only_one_installer(self):
        profiles={'Big':{'rows':[]},'Mini':{'rows':[]}}
        choice=dict(vm='SONIC',profile='Big',role=None)
        for answers,extra in ((['','1',''],False),(['2','172.20.0.250','1',''],True)):
            inputs=iter(answers)
            with patch.object(single.os,'geteuid',return_value=0,create=True), patch.object(single,'check_lab_vm') as check, patch.object(single,'execute_lab_vm') as execute:
                single.install_single_vm(choice,profiles,read=lambda prompt:next(inputs),write=lambda text:None)
            execute.assert_called_once()
            vm,lab,env=execute.call_args.args
            self.assertEqual((vm[0],lab),('SONIC',1))
            self.assertEqual(env.get('SONIC_NEW_SWITCH')=='1',extra)
            self.assertEqual(env.get('SONIC_MANAGEMENT_IP'),'172.20.0.250' if extra else None)
            self.assertEqual(env['SONIC_PORTS'],'20')

    def test_later_wazuh_install_selects_primary_vlan200_and_rejects_occupied_or_old_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'vms').mkdir()
            row=next(vm for vm in single.SINGLE_VMS if vm[0]=='WAZUH')
            data=dict(name='SW_LAN1',switch_vmid=1901,topology='single-20-v1',ready=True,port_plan=guest_config.load_plan())
            file=root/'SW_LAN1.json';file.write_text(json.dumps(data))
            run=lambda *a,**k:SimpleNamespace(stdout=json.dumps([{'vmid':1901,'name':'lab1-sonicsw01'}]))
            env={'CYBERLAB_NETWORK_MODE':'ovs'}
            with patch.object(switch_ports,'VM_CONFIGS',root/'vms'):
                single.detect_single_network(row,1,env,state_root=root,run=run)
                self.assertEqual(env['CYBERLAB_NETWORK_MODE'],'sonic')
                self.assertEqual(big_network.endpoint_bridges(1,'WAZUH'),{'BRIDGE':'SW_LAN1_Eth32'})
                (root/'vms/1050.conf').write_text('[snapshot]\nnet0: virtio=00:00:00:00:00:01,bridge=SW_LAN1_Eth32\n')
                with self.assertRaisesRegex(ValueError,'allerede i brug'):
                    single.detect_single_network(row,1,env,state_root=root,run=run)
                (root/'vms/1050.conf').unlink()
                data['ready']=False;file.write_text(json.dumps(data))
                with self.assertRaisesRegex(ValueError,'færdige 20-port'):
                    single.detect_single_network(row,1,env,state_root=root,run=run)
                with self.assertRaisesRegex(ValueError,'mangler i SONIC/port-plan.json'):
                    single.detect_single_network(('NEWVM',),1,env,state_root=root,run=run)

    def test_extra_switch_uses_free_identity_without_reusing_primary_or_existing_state(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(install,'STATE',Path(tmp)):
            (Path(tmp)/'SW_LAN2.json').write_text('{}')
            guests=[{'vmid':1901,'name':'lab1-sonicsw01'},{'vmid':1903,'name':'lab1-sonicsw03'}]
            args=SimpleNamespace(lab=1,lan=1,management_ip='172.20.0.250')
            with patch.object(install,'command',return_value=json.dumps(guests)):
                install.select_new_switch(args)
            self.assertEqual(args.lan,4)
            settings=big_network.identity(1,args.lan,args.management_ip)
            self.assertEqual(settings['name'],'SW_LAN4')
            self.assertEqual(settings['management_bridge'],'lab1_oobm')
            self.assertEqual(settings['address'],'172.20.0.250')
            args.management_ip='172.20.0.201'
            with self.assertRaisesRegex(ValueError,'reserved'):install.select_new_switch(args)

    def test_saved_topology_preserves_owner_and_tracks_readiness_for_later_installs(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(install,'STATE',Path(tmp)):
            path=Path(tmp)/'SW_LAN1.json'
            path.write_text(json.dumps(dict(switch_vmid=1901,ports=20)))
            args=SimpleNamespace(lab=1,vmid=1901)
            install.save_topology(args,big_network.identity(1),False)
            self.assertFalse(json.loads(path.read_text())['ready'])
            install.save_topology(args,big_network.identity(1),True)
            data=json.loads(path.read_text())
            self.assertEqual(data['management_address'],'172.20.0.201')
            self.assertEqual(data['port_plan'],guest_config.load_plan())
            self.assertTrue(data['ready'])
            args.vmid=1902
            with self.assertRaisesRegex(ValueError,'ownership changed'):
                install.save_topology(args,big_network.identity(1),True)

    def test_mrnobody_shared_single_installer_checks_its_fixed_sonic_cables(self):
        inventory=dict(vmids=[1901],bridges=['SW_LAN1_Eth24','SW_LAN1_Eth44','SW_LAN1_Eth76','lab1_oobm'],
                       disk_storages=['local-lvm'],snippet_storages=['local'],checked_at_utc='fixture')
        vm = next(vm for vm in menu.VMS if vm[0] == 'MRNOBODY')
        env = dict(CYBERLAB_NETWORK_MODE='sonic', LVM='local-lvm', LOCAL='local')
        with patch.object(single, 'inspect_host', return_value=inventory):
            single.check_lab_vm(vm, 1, env, run=lambda *a, **k: SimpleNamespace(stdout='[]'))
            inventory['bridges'].remove('SW_LAN1_Eth76')
            with self.assertRaisesRegex(ValueError, 'SW_LAN1_Eth76'):
                single.check_lab_vm(vm, 1, env, run=lambda *a, **k: SimpleNamespace(stdout='[]'))

    def test_existing_sonic_lab_can_use_its_formerly_spare_lan3_port(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'vms').mkdir()
            vm = next(vm for vm in menu.VMS if vm[0] == 'MRNOBODY')
            plan = guest_config.load_plan()
            port = plan[-1]
            for key in ('role', 'nic', 'variable'):
                port.pop(key)
            state = root / 'SW_LAN1.json'
            state.write_text(json.dumps(dict(switch_vmid=1901, topology='single-20-v1', ready=True, port_plan=plan)))
            def inventory(*args, **options):
                return SimpleNamespace(stdout='[{"vmid":1901,"name":"lab1-sonicsw01"}]')
            with patch.object(switch_ports, 'VM_CONFIGS', root / 'vms'):
                env = {}
                single.detect_single_network(vm, 1, env, state_root=root, run=inventory)
                self.assertEqual(env['CYBERLAB_NETWORK_MODE'], 'sonic')
                (root / 'vms/1050.conf').write_text('net0: virtio=00:00:00:00:00:01,bridge=SW_LAN1_Eth76\n')
                with self.assertRaisesRegex(ValueError, 'allerede i brug'):
                    single.detect_single_network(vm, 1, {}, state_root=root, run=inventory)


if __name__=='__main__':unittest.main()

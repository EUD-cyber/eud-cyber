"""Big menu costs, immutable wiring slots, LAN3 and non-destructive cable plans."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'SONIC'))
import big_network as network
import installer_menu as menu
import single_vm_install as single
from test_installer_menu import Screen, FAKE_CURSES


class BigNetworkTests(unittest.TestCase):
    def test_big_menu_selects_network_before_options_and_accounts_for_all_switches(self):
        profiles={p:menu.hardware(ROOT,p,{}) for p in ('Big','Mini')}
        view=menu.Menu(profiles)
        with patch.dict(sys.modules,{'curses':FAKE_CURSES}):
            result=view.run(Screen([10,258,10,10],size=(24,76)))
        self.assertEqual(result,dict(profile='Big',labs=1,components=[],network_mode='sonic'))
        base=menu.totals(profiles['Big']['rows'],base_only=True)
        sonic=view.resource_total(profiles['Big']['rows'],labs=2,base_only=True)
        self.assertEqual(sonic['cpu'],2*(base['cpu']+4))
        self.assertEqual(sonic['memory_mib'],2*(base['memory_mib']+4096))
        self.assertEqual(sonic['disk_gib'],2*(base['disk_gib']+16))
        self.assertEqual(sonic['vms'],10)
        view.labs=16;view.selected=set(menu.OPTIONS)
        with patch.dict(sys.modules,{'curses':FAKE_CURSES}):
            for stage in ('network','options'):
                view.stage=stage;view.draw(Screen(size=(24,76)))
        with self.assertRaises(ValueError):
            menu.validate_selection(dict(profile='Mini',labs=1,components=[],network_mode='sonic'))

    def test_fixed_slots_and_lab_names_are_independent_of_optional_selection(self):
        self.assertEqual(network.endpoint_bridges(1,'KALI01'),{'BRIDGE':'SW_LAN1_Eth4'})
        self.assertEqual(network.endpoint_bridges(1,'KALI02'),{'BRIDGE':'SW_LAN1_Eth12'})
        self.assertEqual(network.endpoint_bridges(1,'MRNOBODY'),
                         {'BRIDGE':'SW_LAN1_Eth24','BRIDGE2':'SW_LAN1_Eth44','LAN3_BRIDGE':'SW_LAN1_Eth76'})
        self.assertEqual(network.endpoint_bridges(1,'OPNSENSE'),{'LAN_BRIDGE':'SW_LAN1_Eth0','LAN_BRIDGE1':'SW_LAN1_Eth28','LAN3_BRIDGE':'SW_LAN1_Eth48'})
        names=[]
        for lab in range(1,17):
            for lan in (1,2,3):
                identity=network.identity(lab,lan,f'172.20.0.{200+lan}')
                names.extend(bridge for _,bridge,_,_ in network.ports.wiring(identity['name'],31))
                self.assertEqual(identity['management_bridge'],f'lab{lab}_oobm')
        self.assertEqual(len(names),len(set(names)))
        self.assertTrue(all(len(name)<=15 for name in names))
        self.assertEqual(network.endpoint_bridges(16,'WAZUH')['BRIDGE'],'L16_SW1_Eth32')

    def test_single_environment_explicitly_disables_inherited_big_wiring(self):
        profiles={p:menu.hardware(ROOT,p,{}) for p in ('Big','Mini')}
        _,_,env=single.single_environment(dict(vm='KALI01',profile='Big',role=None),profiles,
            {'CYBERLAB_NETWORK_MODE':'sonic','SONIC_RESERVED_VMIDS':'1901,1902,1903'})
        self.assertEqual(env['CYBERLAB_NETWORK_MODE'],'ovs')
        self.assertNotIn('SONIC_RESERVED_VMIDS',env)

    def test_lan3_xml_preserves_existing_interface_numbers_and_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/'config.xml'
            file.write_text('<opnsense><interfaces><lan><if>vtnet0</if></lan><opt1><if>vtnet2</if></opt1><opt2><if>vtnet3</if></opt2></interfaces><filter><rule><descr>old rule</descr></rule></filter></opnsense>')
            network.add_lan3(file)
            root=ET.parse(file).getroot()
            self.assertEqual(root.findtext('interfaces/opt1/if'),'vtnet2')
            self.assertEqual(root.findtext('interfaces/opt2/if'),'vtnet3')
            self.assertEqual(root.findtext('interfaces/opt3/if'),'vtnet4')
            self.assertEqual(root.findtext('interfaces/opt3/ipaddr'),'192.168.3.1')
            self.assertEqual(root.findtext('filter/rule/descr'),'old rule')
            self.assertEqual(root.findall('filter/rule')[-1].findtext('source/network'),'opt3')
            before=file.read_bytes()
            with self.assertRaises(ValueError): network.add_lan3(file)
            self.assertEqual(file.read_bytes(),before)


class CablePreparationTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name);self.p=network.ports
        for key in ('INTERFACES','STATE','SNIPPETS','VM_CONFIGS'):
            scope=patch.object(self.p,key,self.root/key);scope.start();self.addCleanup(scope.stop)
        self.p.SNIPPETS.mkdir();self.p.VM_CONFIGS.mkdir()
        self.p.INTERFACES.write_text('auto vmbr0\niface vmbr0 inet static\n    address 10.0.0.100/24\n')
        self.calls=[];self.foreign=False;self.bridges={};self.live={};self.inventory=[{'vmid':1901}];self.fail_bridge=None
        scope=patch.object(self.p,'command',side_effect=self.command);scope.start();self.addCleanup(scope.stop)

    def command(self,*args,check=True):
        self.calls.append(args)
        if args[:2]==('pvesh','get'):
            return SimpleNamespace(stdout=json.dumps(self.inventory),returncode=0)
        if args[:2]==('ovs-vsctl','br-exists'):
            return SimpleNamespace(stdout='',returncode=0 if args[2].endswith('oobm') or args[2] in self.bridges or self.foreign else 2)
        if args[:4]==('ovs-vsctl','--if-exists','get','Bridge'):
            value=self.bridges.get(args[4],9999)
            return SimpleNamespace(stdout='' if value is None else str(value),returncode=0)
        if args[:2]==('ovs-vsctl','list-ports'):
            return SimpleNamespace(stdout=self.live.get(args[2],''),returncode=0)
        if args[:3]==('ovs-vsctl','--may-exist','add-br'):
            if self.fail_bridge==args[3]:
                self.fail_bridge=None
                raise subprocess.CalledProcessError(1,args)
            self.bridges[args[3]]=int(next(value.split('=',1)[1] for value in args if value.startswith('external_ids:cyberlab_switch_vmid=')))
        if args[:3]==('ovs-vsctl','--if-exists','del-br'):
            self.bridges.pop(args[3],None)
        return SimpleNamespace(stdout='',returncode=0)

    def test_prepare_creates_cables_and_owned_reservations_without_creating_any_vm(self):
        ids=network.prepare(2)
        self.assertEqual(ids,[1902,2901])
        self.assertFalse(any(args[0]=='qm' for args in self.calls))
        for name,owner in [('SW_LAN1',1902),('L2_SW1',2901)]:
            state=json.loads((self.p.STATE/(name+'.json')).read_text())
            self.assertEqual(state['switch_vmid'],owner)
            self.assertEqual(state['port_naming'],'sonic')
        text=self.p.INTERFACES.read_text()
        self.assertIn('address 10.0.0.100/24',text)
        self.assertIn('iface L2_SW1_Eth76 inet manual',text)
        self.assertNotIn('L2_SW2', text)
        self.assertEqual(len(list((self.p.STATE/'backups').glob('*/interfaces'))),1)

    def test_foreign_bridge_is_rejected_before_writing_interfaces_or_state(self):
        self.foreign=True;original=self.p.INTERFACES.read_text()
        with self.assertRaises(self.p.PortError): network.prepare(1)
        self.assertEqual(self.p.INTERFACES.read_text(),original)
        self.assertFalse(self.p.STATE.exists())

    def legacy(self):
        self.inventory=[]
        self.p.STATE.mkdir(exist_ok=True)
        state=self.p.STATE/'SW_LAN1.json'
        state.write_text(json.dumps(dict(version=1,name='SW_LAN1',switch_vmid=1901,ports=2)))
        rows=self.p.wiring('SW_LAN1',2,'ordinal')
        for _,name,_,_ in rows: self.bridges[name]=1901
        cfg=self.p.SNIPPETS/'cyberlab-SW_LAN1.cfg'
        cfg.write_text(self.p.snippet(rows))
        return state,cfg

    def test_correct_unused_cables_can_be_prepared_twice_without_vm_changes(self):
        first=network.prepare(1)
        original=self.p.INTERFACES.read_text()
        self.calls=[]
        self.assertEqual(network.prepare(1),first)
        self.assertEqual(self.p.INTERFACES.read_text(),original)
        self.assertFalse(any(args[0]=='qm' for args in self.calls))
        self.assertFalse(any('del-br' in args for args in self.calls))

    def test_ifreload_bridges_without_metadata_require_matching_persistent_ownership(self):
        ids=network.prepare(1)
        self.bridges={name:None for name in self.bridges}
        self.assertEqual(network.prepare(1),ids)
        self.assertEqual(self.bridges['SW_LAN1_Eth0'],ids[0])
        # A retained record alone cannot adopt an unmarked runtime-only bridge.
        self.p.INTERFACES.write_text('auto lo\niface lo inet loopback\n')
        self.bridges['SW_LAN1_Eth0']=None
        with self.assertRaisesRegex(self.p.PortError,'Foreign OVS ownership'): network.prepare(1)

    def test_ifreload_does_not_override_foreign_metadata_or_changed_stanza(self):
        network.prepare(1)
        self.bridges['SW_LAN1_Eth0']=9999
        with self.assertRaisesRegex(self.p.PortError,'Foreign OVS ownership'): network.prepare(1)
        self.bridges['SW_LAN1_Eth0']=None
        self.p.INTERFACES.write_text(self.p.INTERFACES.read_text().replace('iface SW_LAN1_Eth0 inet manual','iface SW_LAN1_Eth0 inet static'))
        with self.assertRaisesRegex(self.p.PortError,'inet manual'): network.prepare(1)

    def test_retired_legacy_state_migrates_to_current_empty_cables_with_backup(self):
        state,cfg=self.legacy()
        old=state.read_text()
        self.assertEqual(network.prepare(1),[1901])
        self.assertFalse(cfg.exists())
        self.assertNotIn('SW_LAN1_port1',self.bridges)
        self.assertEqual(self.bridges['SW_LAN1_Eth0'],1901)
        self.assertEqual(self.bridges['SW_LAN1_Eth28'],1901)
        updated=json.loads(state.read_text())
        self.assertEqual(updated['port_naming'],'sonic')
        self.assertNotIn('legacy_port_naming',updated)
        backups=list((self.p.STATE/'backups').glob('*/SW_LAN1.json'))
        self.assertEqual(backups[0].read_text(),old)
        self.assertTrue(list((self.p.STATE/'backups').glob('*/cyberlab-SW_LAN1.cfg')))
        self.assertIn('address 10.0.0.100/24',self.p.INTERFACES.read_text())

    def test_live_vm_id_references_ports_or_foreign_owner_prevent_reuse(self):
        state,cfg=self.legacy()
        original=self.p.INTERFACES.read_text()
        self.inventory=[{'vmid':1901,'name':'some-VM'}]
        with self.assertRaisesRegex(self.p.PortError,'VMID 1901 still exists'): network.prepare(1)
        self.inventory=[]
        reference=self.p.VM_CONFIGS/'1000.conf'
        reference.write_text('[snapshot]\nnet0: virtio=00:00:00:00:00:01,bridge=SW_LAN1_port1\n')
        with self.assertRaisesRegex(self.p.PortError,'1000.conf'): network.prepare(1)
        reference.unlink()
        self.live['SW_LAN1_port1']='tap9999i0'
        with self.assertRaisesRegex(self.p.PortError,'live ports'): network.prepare(1)
        self.live.clear();self.bridges['SW_LAN1_port1']=9999
        with self.assertRaisesRegex(self.p.PortError,'Foreign OVS ownership'): network.prepare(1)
        self.assertEqual(self.p.INTERFACES.read_text(),original)
        self.assertFalse((self.p.STATE/'backups').exists())

    def test_edited_legacy_snippet_is_not_deleted(self):
        state,cfg=self.legacy()
        cfg.write_text(cfg.read_text()+'# manually changed\n')
        with self.assertRaisesRegex(self.p.PortError,'Edited/unowned'): network.prepare(1)
        self.assertTrue(cfg.exists())
        self.assertEqual(json.loads(state.read_text())['version'],1)

    def test_interrupted_migration_is_resumable_without_losing_old_ownership(self):
        state,cfg=self.legacy()
        self.fail_bridge='SW_LAN1_Eth4'
        with self.assertRaises(subprocess.CalledProcessError): network.prepare(1)
        self.assertEqual(json.loads(state.read_text())['legacy_port_naming'],'ordinal')
        self.assertEqual(network.prepare(1),[1901])
        self.assertNotIn('SW_LAN1_port1',self.bridges)
        self.assertNotIn('legacy_port_naming',json.loads(state.read_text()))


@unittest.skipUnless(shutil.which('bash') and sys.platform=='linux','Linux Bash fixture')
class ShellWiringTests(unittest.TestCase):
    def test_actual_opnsense_scripts_keep_wan_oobm_and_add_lan3_only_in_sonic_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'OPNSENSE').mkdir();(root/'LOGS').mkdir();(root/'bin').mkdir()
            shutil.copytree(ROOT/'SONIC',root/'SONIC',ignore=shutil.ignore_patterns('__pycache__'))
            shutil.copyfile(ROOT/'OPNSENSE/generate_config.sh',root/'OPNSENSE/generate_config.sh')
            source=(ROOT/'OPNSENSE/OPNSENSE_installer.sh').read_text(encoding='utf-8')
            # Start inside the reserved range to test the foreground allocator skip.
            source=source.replace('START_VMID=$((LAB * 1000))','START_VMID=1901')
            (root/'OPNSENSE/OPNSENSE_installer.sh').write_text(source)
            for suffix in ('.img','.img.bz2'):
                (root/'OPNSENSE'/('OPNsense-25.7-nano-amd64'+suffix)).write_bytes(b'fixture')
            qm=root/'bin/qm'
            qm.write_text('''#!/usr/bin/env python3
import json,os,sys
from pathlib import Path
if sys.argv[1]=='create':
    Path(os.environ['CAPTURE']).write_text(json.dumps(sys.argv[1:]))
    sys.exit(88)  # Deliberately stop before disk import/VM start.
if sys.argv[1]=='list':
    print('VMID NAME');sys.exit(0)
sys.exit(1)
''');qm.chmod(0o755)
            iso=root/'bin/genisoimage'
            iso.write_text('#!/bin/bash\nprintf "iso rebuilt\\n" >> "$ISO_EVENTS"\n');iso.chmod(0o755)
            for mode,ot in (('sonic','0'),('ovs','0'),('ovs','1')):
                env=dict(os.environ,PATH=str(root/'bin')+':'+os.environ['PATH'],CYBERLAB_NETWORK_MODE=mode,
                         CYBERLAB_OT_ENABLED=ot,
                         SONIC_RESERVED_VMIDS='1901,1902,1903',BRIDGE='vmbr0',CAPTURE=str(root/'qm.json'),
                         ISO_EVENTS=str(root/'iso-events'),OPNSENSE_VERSION='25.7',OPNSENSE_IMG_URL='https://example.test/OPNsense-25.7-nano-amd64.img.bz2')
                generated=subprocess.run(['bash','OPNSENSE/generate_config.sh','1'],cwd=root,env=env,input='1\n',text=True,capture_output=True,timeout=10)
                self.assertEqual(generated.returncode,0,generated.stdout+generated.stderr)
                config=ET.parse(root/'OPNSENSE/lab1/iso/conf/config.xml').getroot()
                self.assertEqual(config.findtext('interfaces/opt2/if'),'vtnet3')
                has_lan3 = mode=='sonic' or ot=='1'
                self.assertEqual(config.findtext('interfaces/opt3/if'),'vtnet4' if has_lan3 else None)
                if has_lan3:
                    self.assertEqual(config.findtext('interfaces/opt3/descr'),'LAN3/OT')
                    self.assertEqual(config.findtext('nat/outbound/mode'),'automatic')
                    for interface in ('lan','opt1','opt3'):
                        rule=next(r for r in config.findall('filter/rule') if r.findtext('interface')==interface)
                        self.assertEqual(rule.findtext('type'),'pass')
                        self.assertEqual(rule.findtext('source/network'),interface)
                        self.assertIsNotNone(rule.find('destination/any'))
                result=subprocess.run(['bash','OPNSENSE/OPNSENSE_installer.sh','1'],cwd=root,env=env,input='',text=True,capture_output=True,timeout=10)
                self.assertEqual(result.returncode,88,result.stdout+result.stderr)
                args=json.loads((root/'qm.json').read_text())
                self.assertEqual(args[1],'1904')
                self.assertEqual(args[args.index('--net1')+1],'virtio,bridge=vmbr0')
                self.assertEqual(args[args.index('--net3')+1],'virtio,bridge=lab1_oobm')
                self.assertEqual(args[args.index('--net0')+1],'virtio,bridge='+('SW_LAN1_Eth0' if mode=='sonic' else 'lab1_lan1'))
                self.assertEqual(args[args.index('--net2')+1],'virtio,bridge='+('SW_LAN1_Eth28' if mode=='sonic' else 'lab1_lan2'))
                if mode=='sonic': self.assertEqual(args[args.index('--net4')+1],'virtio,bridge=SW_LAN1_Eth48')
                elif ot=='1': self.assertEqual(args[args.index('--net4')+1],'virtio,bridge=lab1_lan3')
                else: self.assertNotIn('--net4',args)
            self.assertEqual((root/'iso-events').read_text().splitlines(),['iso rebuilt']*3)

    def test_role_hook_maps_only_data_variables_and_keeps_management(self):
        for role,expected in network.ENDPOINTS.items():
            script='source "$1"; LAB=2; BRIDGE1=lab2_oobm; cyberlab_sonic_network "$2"; '
            script+='printf "%s\\n" "${BRIDGE:-}" "${BRIDGE2:-}" "${LAN_BRIDGE:-}" "${LAN_BRIDGE1:-}" "${LAN3_BRIDGE:-}" "$BRIDGE1"'
            result=subprocess.run(['bash','-ec',script,'test',str(ROOT/'SONIC/network.sh'),role],
                env=dict(os.environ,CYBERLAB_NETWORK_MODE='sonic'),check=True,capture_output=True,text=True)
            values=result.stdout.splitlines()
            actual=dict(zip(['BRIDGE','BRIDGE2','LAN_BRIDGE','LAN_BRIDGE1','LAN3_BRIDGE'],values[:5]))
            for key,value in network.endpoint_bridges(2,role).items(): self.assertEqual(actual[key],value)
            self.assertEqual(values[5],'lab2_oobm')


if __name__=='__main__': unittest.main()

"""OT foundation integration: roles, cabling, profiles and isolated host changes."""
import importlib.util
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
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'SONIC'))
import installer_menu as menu
import single_vm_install as single
import big_network
import guest_config
import switch_ports


def load(name):
    spec = importlib.util.spec_from_file_location('ot_'+name, ROOT/'OT-SRV01'/(name+'.py'))
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


lan3 = load('lan3')
registration = load('register_connection')
userdata = load('prepare_userdata')


class OTTests(unittest.TestCase):
    def test_optional_single_hardware_and_management_profile(self):
        vm = next(row for row in menu.VMS if row[0]=='OTSRV01')
        self.assertFalse(vm[4]); self.assertIn(vm, menu.SINGLE_VMS)
        row = next(r for r in menu.hardware(ROOT,'Big',{})['rows'] if r['tag']=='OTSRV01')
        self.assertEqual((row['cpu'],row['memory_mib'],row['disk_gib']),(2,4096,32))
        sys.path.insert(0,str(ROOT/'GUACVM'))
        import prepare_install
        from install_catalog import connections
        profiles = connections(prepare_install.manifest(1,list(prepare_install.BASE)+['OTSRV01']))
        ot = next(p for p in profiles if p['component']=='OTSRV01')
        self.assertEqual((ot['body']['host'],ot['body']['username'],ot['body']['port']),('172.20.0.30','ubuntu',22))
        self.assertEqual(prepare_install.inventory_components([dict(name='lab1-OT-SRV01')],1),['GUACVM','OTSRV01'])

    def test_userdata_has_docker_but_no_exercise_autostart_or_mutable_downloads(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'userdata.yaml';path.write_text('stale snippet')
            userdata.render(path);cloud=yaml.safe_load(path.read_text())
        self.assertIn('docker-compose-v2',cloud['packages'])
        self.assertEqual(cloud['users'][0]['name'],'ubuntu')
        self.assertIn('hashed_passwd',cloud['users'][0])
        self.assertEqual(cloud['power_state']['condition'],['test','-f','/var/lib/cyberlab-ot/bootstrap.ready'])
        self.assertFalse(any('compose up' in str(v) or 'docker run' in str(v) or 'wget ' in str(v) for v in cloud.values()))
        self.assertTrue(any(f['path']=='/opt/ot-lab/README.md' for f in cloud['write_files']))

    def test_existing_ready_switch_accepts_only_previous_spare_assignment_and_checks_occupation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'vms').mkdir()
            previous=[dict(row) for row in guest_config.load_plan()]
            for key in ('role','nic','variable'): previous[18].pop(key)
            data=dict(switch_vmid=1901,topology='single-20-v1',ready=True,port_plan=previous)
            file=root/'SW_LAN1.json';file.write_text(json.dumps(data))
            run=lambda *a,**k:SimpleNamespace(stdout=json.dumps([dict(vmid=1901,name='lab1-sonicsw01')]))
            vm=next(v for v in menu.VMS if v[0]=='OTSRV01'); env={}
            with patch.object(switch_ports,'VM_CONFIGS',root/'vms'):
                single.detect_single_network(vm,1,env,state_root=root,run=run)
                self.assertEqual(env['CYBERLAB_NETWORK_MODE'],'sonic')
                self.assertEqual(big_network.endpoint_bridges(1,'OTSRV01'),{'BRIDGE':'SW_LAN1_Eth72'})
                (root/'vms/1050.conf').write_text('net0: virtio=00:00:00:00:00:01,bridge=SW_LAN1_Eth72\n')
                with self.assertRaisesRegex(ValueError,'allerede i brug'): single.detect_single_network(vm,1,env,state_root=root,run=run)
                (root/'vms/1050.conf').unlink()
                data['port_plan'][18]['vlan']=200; file.write_text(json.dumps(data))
                with self.assertRaisesRegex(ValueError,'færdige 20-port'): single.detect_single_network(vm,1,env,state_root=root,run=run)

    def test_bridge_creation_is_local_persistent_idempotent_and_preserves_wan(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'interfaces'; original='auto vmbr0\niface vmbr0 inet static\n    address 10.1.1.100/24\n'
            path.write_text(original); calls=[]; exists=False
            def run(args,**kw):
                nonlocal exists
                calls.append(args)
                if args[:2]==['ovs-vsctl','br-exists']: return SimpleNamespace(returncode=0 if exists else 2)
                if args[:2]==['ovs-vsctl','add-br']: exists=True
                return SimpleNamespace(returncode=0 if exists else 1)
            lan3.prepare(1,interfaces=path,run=run)
            self.assertEqual(path.read_text(),original)
            self.assertFalse(any('add-br' in c for c in calls))
            lan3.prepare(1,apply=True,interfaces=path,run=run)
            content=path.read_text();self.assertTrue(content.startswith(original));self.assertIn('iface lab1_lan3 inet manual',content)
            lan3.prepare(1,apply=True,interfaces=path,run=run)
            self.assertEqual(path.read_text(),content)
            self.assertEqual(sum('add-br' in c for c in calls),1)
            self.assertTrue(all('vmbr0' not in c for c in calls))
            path.write_text(content.replace('iface lab1_lan3 inet manual','iface lab1_lan3 inet static'))
            with self.assertRaisesRegex(ValueError,'nonstandard'):lan3.prepare(1,apply=True,interfaces=path,run=run)

    def test_registration_appends_without_replacing_existing_profiles_and_checks_lab(self):
        profile=json.loads((ROOT/'OT-SRV01/connections.json').read_text())
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'installation-manifest.json'
            plan=dict(version=1,lab=2,components=['GUACVM'],profiles=[{'component':'GUACVM','custom':'retained'}])
            path.write_text(json.dumps(plan))
            with self.assertRaises(ValueError):registration.add_profile(path,1,profile)
            self.assertTrue(registration.add_profile(path,2,profile))
            result=json.loads(path.read_text());self.assertEqual(result['profiles'][0],plan['profiles'][0])
            before=path.read_bytes();self.assertFalse(registration.add_profile(path,2,profile));self.assertEqual(path.read_bytes(),before)


@unittest.skipUnless(sys.platform == 'linux', 'Linux Bash fixture; host operations are stubbed')
class OTInstallerTests(unittest.TestCase):
    def test_installer_snapshot_is_health_gated_and_nics_use_vlan300_and_oobm(self):
        for failed in (False, True):
            with self.subTest(failed=failed), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);(root/'bin').mkdir();(root/'snippets').mkdir()
                shutil.copytree(ROOT/'OT-SRV01',root/'OT-SRV01')
                shutil.copytree(ROOT/'SONIC',root/'SONIC')
                shutil.copytree(ROOT/'DOCKERFILES/OT-LAB',root/'DOCKERFILES/OT-LAB',ignore=shutil.ignore_patterns('__pycache__'))
                # The isolated Bash fixture has no checkout. Use the actual, verified
                # source plan while testing the installer lifecycle without network.
                helper=root/'DOCKERFILES/OT-LAB/ot_assets.py'
                plan=userdata.ot_assets.local_plan('ot','a'*40)
                helper.write_text(helper.read_text()+'\nlocal_plan=lambda role: '+repr(plan)+'\n')
                script=root/'OT-SRV01/ot-srv01_install.sh'
                script.write_text(script.read_text().replace('[[ "$EUID" -eq 0 ]]','true'))
                (root/'noble-server-cloudimg-amd64.img').write_bytes(b'local image fixture')
                def stub(name,text):
                    path=root/'bin'/name;path.write_text(text);path.chmod(0o755)
                stub('pvesh','#!/bin/sh\necho "[]"\n')
                stub('ip','#!/bin/sh\nexit 0\n')
                stub('qemu-img','#!/bin/sh\nexit 0\n')
                stub('pvesm', '#!/bin/sh\necho "$FIXTURE/snippets/userdata.yaml"\n')
                stub('qm', '''#!/usr/bin/env python3
import json,os,sys
from pathlib import Path
root=Path(os.environ['FIXTURE']);args=sys.argv[1:]
with (root/'events').open('a') as f:f.write(json.dumps(args)+'\\n')
if args[0]=='config':print('unused0: local-lvm:vm-1000-disk-1')
elif args[0]=='start':(root/'status').write_text('running')
elif args[0]=='shutdown':(root/'status').write_text('stopped')
elif args[0]=='status':print('status: '+(root/'status').read_text())
elif args[:2]==['guest','exec']:
    failure='/usr/bin/test' in args
    code=0 if (failure and os.environ['FAILED']=='1') or (not failure and os.environ['FAILED']=='0') else 1
    print(json.dumps(dict(exited=1,exitcode=code)))
''')
                env=dict(os.environ,PATH=str(root/'bin')+':'+os.environ['PATH'],FIXTURE=str(root),
                         CYBERLAB_NETWORK_MODE='sonic',FAILED=str(int(failed)),LVM='local-lvm',LOCAL='local')
                result=subprocess.run(['bash',str(script),'1'],cwd=root,env=env,capture_output=True,text=True,timeout=20)
                events=[json.loads(line) for line in (root/'events').read_text().splitlines()]
                self.assertEqual(result.returncode,1 if failed else 0,result.stdout+result.stderr)
                create=next(e for e in events if e[0]=='create')
                self.assertEqual(create[create.index('--net0')+1],'virtio,bridge=SW_LAN1_Eth72')
                self.assertEqual(create[create.index('--net1')+1],'virtio,bridge=lab1_oobm')
                imported=next(e for e in events if e[0]=='set')
                self.assertEqual(imported[imported.index('--scsi0')+1],'local-lvm:vm-1000-disk-1')
                self.assertEqual(imported[imported.index('--ipconfig0')+1],'ip=192.168.3.20/24,gw=192.168.3.1')
                snapshots=[e for e in events if e[0]=='snapshot']
                self.assertEqual(len(snapshots),0 if failed else 1)


if __name__=='__main__':unittest.main()

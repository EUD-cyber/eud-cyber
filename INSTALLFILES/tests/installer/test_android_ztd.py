"""Android disk installation, ownership and managed Guacamole registration."""
import copy
import gzip
import importlib.util
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from ANDROID01 import console_proxy as proxy, disk_image as disk, health
from ANDROID01 import register_connection as registration
spec=importlib.util.spec_from_file_location('ztd_android_install',ROOT/'ANDROID01/install.py')
installer=importlib.util.module_from_spec(spec);spec.loader.exec_module(installer)


def state(lab=1):
    return dict(owner=proxy.OWNER,lab=lab,vmid=lab*1000+12,
                vm_uuid=f'00000000-0000-0000-0000-{lab:012d}',vnc_password='TestOnly',ready=True)


def cpio(name,data):
    name=name.encode()+b'\0'
    values=[1,0o100755,0,0,1,0,len(data),0,0,0,0,len(name),0]
    entry=b'070701'+b''.join(f'{v:08x}'.encode() for v in values)+name
    entry+=b'\0'*(-len(entry)%4)
    entry+=data
    return entry+b'\0'*(-len(entry)%4)


class AndroidZtdTests(unittest.TestCase):
    def test_patch_preserves_vendor_payloads_and_rejects_unknown_handoff(self):
        original=cpio('init',b'#!/bin/sh\nexec ${SWITCH:-switch_root} /android /init\n')
        payload=cpio('bin/vendor-binary',b'unchanged binary data')
        image=gzip.compress(original+payload+cpio('TRAILER!!!',b''))
        patched=gzip.decompress(disk.patched_initrd(image))
        self.assertIn(payload,patched)
        self.assertIn(b'CYBERLAB_INIT',patched)
        self.assertIn(b'ro.adb.secure=1',patched)
        self.assertIn(b'bootstrap',patched)
        self.assertIn('HWACCEL=0',disk.grub_config())
        self.assertIn('androidboot.enable_console=1',disk.grub_config())
        for bad in (cpio('init',b'unknown init'),b'not cpio'):
            with self.assertRaises(ValueError):disk.patched_initrd(gzip.compress(bad))

    def test_android_ethernet_store_has_static_oobm_without_dns_or_gateway(self):
        stream=io.BytesIO(disk.ethernet_config())
        self.assertEqual(struct.unpack('>i',stream.read(4))[0],3)
        def utf():return stream.read(struct.unpack('>H',stream.read(2))[0]).decode()
        self.assertEqual([utf() for _ in range(4)],['ipAssignment','STATIC','linkAddress','172.20.0.40'])
        self.assertEqual(struct.unpack('>i',stream.read(4))[0],24)
        self.assertEqual([utf() for _ in range(5)],['proxySettings','NONE','id','eth1','eos'])
        self.assertEqual(stream.read(),b'')

    def test_proxy_refuses_a_replacement_vm_and_invalid_lab(self):
        record=state()
        config='name: lab1-android01\nsmbios1: uuid='+record['vm_uuid']+'\nnet1: virtio,bridge=lab1_oobm\n'
        with patch.object(proxy,'command',return_value=config):proxy.owned_vm(record)
        for changed in (config.replace('lab1-android01','lab2-android01'),
                        config.replace(record['vm_uuid'],'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa'),
                        config.replace('lab1_oobm','vmbr0')):
            with patch.object(proxy,'command',return_value=changed),self.assertRaises(ValueError):
                proxy.owned_vm(record)
        for lab in (0,17,True):
            with self.assertRaises(ValueError):proxy.identity(lab)
        invalid=dict(record,vnc_password='')
        with self.assertRaises(ValueError):proxy.validate(invalid)

    def test_manifest_upgrades_empty_live_profile_but_protects_existing_connections(self):
        profile=dict(version=1,component='ANDROID01',name='Android01',host=proxy.ENDPOINT,
                     category='Mobile',connections=[dict(key='gui',protocol='vnc',port=5900,password='TestOnly')])
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'manifest.json'
            existing=dict(version=1,lab=1,components=['GUACVM','ANDROID01'],profiles=[
                {'component':'GUACVM','connections':[{'key':'ssh'}]},dict(profile,connections=[])])
            path.write_text(json.dumps(existing))
            registration.update_manifest(path,1,profile)
            data=json.loads(path.read_text())
            self.assertEqual(data['profiles'][0],existing['profiles'][0])
            self.assertEqual(data['profiles'][1],profile)
            self.assertFalse(registration.update_manifest(path,1,profile))
            with self.assertRaisesRegex(ValueError,'protected'):
                registration.update_manifest(path,1,dict(profile,host='172.20.0.99'))
            before=path.read_bytes()
            with self.assertRaises(ValueError):registration.update_manifest(path,2,profile)
            self.assertEqual(path.read_bytes(),before)

    def test_dynamic_profile_requires_ready_owned_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.assertEqual(registration.profile(1,state_root=root)['connections'],[])
            record=state();proxy.atomic(root/'lab1.json',dict(record,ready=False))
            self.assertEqual(registration.profile(1,state_root=root)['connections'],[])
            proxy.atomic(root/'lab1.json',record)
            with patch.object(proxy,'owned_vm'):
                profile=registration.profile(1,state_root=root)
            self.assertEqual(profile['host'],proxy.ENDPOINT)
            self.assertEqual(profile['connections'][0]['password'],record['vnc_password'])
            with patch.object(proxy,'owned_vm',side_effect=ValueError('wrong VM')),self.assertRaises(ValueError):
                registration.profile(1,state_root=root)

    def test_readiness_rejects_open_adb_or_missing_management_address(self):
        good='READY=1\nBOOT=1\nUID=0\nADB=stopped\nADBSECURE=1\nLOCK=true\n192.168.4.40/24\n172.20.0.40/24\n'
        self.assertTrue(health.status_ready(good))
        for bad in (good.replace('ADB=stopped','ADB=running'),good.replace('ADBSECURE=1','ADBSECURE=0'),
                    good.replace('172.20.0.40/24',''),good.replace('READY=1','READY=0')):
            self.assertFalse(health.status_ready(bad))

    def test_ztd_imports_prepared_disk_and_never_attaches_live_iso(self):
        with tempfile.TemporaryDirectory() as tmp:
            calls=[]
            def run(args,**kw):
                calls.append(args)
                if args[:2]==['pvesh','get']:
                    return SimpleNamespace(stdout=json.dumps([dict(vmid=1000,name='lab1-opnsense',status='running')]))
                if args[:2]==['pvesm','status']:
                    return SimpleNamespace(stdout='Name Type Status\nlocal dir active\n')
                if args[:2]==['pvesm','path']:
                    return SimpleNamespace(stdout=str(Path(tmp)/args[-1].split('/')[-1]))
                if args[:2]==['qm','config']:
                    return SimpleNamespace(stdout='unused0: local-lvm:vm-1001-disk-1\n')
                return SimpleNamespace(stdout='')
            record=state();record['vmid']=1001
            with patch.object(installer,'check_network'),patch.object(installer,'check_mac'),\
                 patch.object(installer,'prepare_tools'),patch.object(disk,'build',return_value=Path(tmp)/'prepared.qcow2'),\
                 patch.object(proxy,'STATE',Path(tmp)/'state'),patch.object(proxy,'create_state',return_value=record),\
                 patch.object(installer,'finish_ztd') as finish:
                installer.create(1,{},run=run,download=Mock())
            create=next(args for args in calls if args[:2]==['qm','create'])
            self.assertEqual([a for a in create if a.startswith('--net')],['--net0','--net1'])
            self.assertIn('virtio=02:cb:04:01:00:01,bridge=lab1_oobm',create)
            self.assertIn('--serial0',create)
            self.assertIn('order=scsi0',create)
            self.assertNotIn('--ide2',create)
            self.assertIn(['qm','set','1001','--scsi0','local-lvm:vm-1001-disk-1'],calls)
            self.assertLess(next(i for i,a in enumerate(calls) if a[:2]==['qm','importdisk']),
                            next(i for i,a in enumerate(calls) if a[:2]==['qm','start']))
            finish.assert_called_once()

    def test_failed_image_build_never_creates_a_vm(self):
        calls=[]
        def run(args,**kw):
            calls.append(args)
            if args[:2]==['pvesm','status']:return SimpleNamespace(stdout='Name Type Status\nlocal dir active\n')
            if args[:2]==['pvesm','path']:return SimpleNamespace(stdout='/tmp/'+args[-1].split('/')[-1])
            return SimpleNamespace(stdout='[]')
        with tempfile.TemporaryDirectory() as tmp,patch.object(proxy,'STATE',Path(tmp)),\
             patch.object(installer,'check_network'),patch.object(installer,'check_mac'),\
             patch.object(installer,'prepare_tools'),patch.object(disk,'build',side_effect=ValueError('bad disk')),\
             self.assertRaises(ValueError):
            installer.create(1,{},run=run,download=Mock())
        self.assertFalse(any(args[:2]==['qm','create'] for args in calls))

    def test_failed_guest_readiness_never_publishes_a_console_or_snapshot(self):
        record=dict(state(),ready=False)
        run=Mock()
        with patch.object(health,'wait_ready',side_effect=RuntimeError('guest not ready')),\
             patch.object(proxy,'install') as console,patch.object(proxy,'atomic') as publish,\
             patch.object(registration,'register') as register,self.assertRaises(RuntimeError):
            installer.finish_ztd(record,{},run)
        console.assert_not_called();publish.assert_not_called();register.assert_not_called()
        run.assert_not_called()


if __name__=='__main__':unittest.main()

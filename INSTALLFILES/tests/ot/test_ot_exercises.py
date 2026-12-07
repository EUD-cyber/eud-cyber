"""Exercise behavior, actual TCP framing, downloads and rendered cloud-init."""
import base64
import importlib.util
import json
from pathlib import Path
import socket
import struct
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
import yaml

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'DOCKERFILES/OT-LAB'))
sys.path.insert(0,str(ROOT/'DOCKERFILES/OT-PROCESS'))
import ot_assets as assets
import server
import client


class ProcessTests(unittest.TestCase):
    def test_control_changes_process_and_manual_alarm(self):
        tank=server.Process();initial=tank.value
        for _ in range(10):tank.step()
        self.assertGreater(tank.value,initial)
        tank.pdu(struct.pack('>BHH',6,5,0))
        tank.pdu(struct.pack('>BHH',6,3,100))
        for _ in range(100):tank.step()
        self.assertEqual(tank.registers[7],1)
        cooling=server.Process('cooling')
        cooling.pdu(struct.pack('>BHH',6,5,0))
        cooling.pdu(struct.pack('>BHH',6,6,100))
        for _ in range(100):cooling.step()
        self.assertGreater(cooling.registers[1],400)
        self.assertEqual(cooling.registers[7],1)

    def test_invalid_multiregister_write_is_atomic_and_readonly_is_rejected(self):
        process=server.Process();before=list(process.registers)
        self.assertEqual(process.pdu(struct.pack('>BHHBHH',16,2,2,4,700,101)),b'\x90\x03')
        self.assertEqual(process.registers,before)
        self.assertEqual(process.pdu(struct.pack('>BHH',6,1,600)),b'\x86\x02')
        self.assertEqual(process.pdu(b'\x03\x00\x00\x00\x00'),b'\x83\x03')

    def test_real_tcp_fragmentation_multiple_requests_and_client(self):
        with server.Server(('127.0.0.1',0),server.Handler) as service:
            service.process=server.Process()
            thread=threading.Thread(target=service.serve_forever,daemon=True);thread.start()
            try:
                host,port=service.server_address
                self.assertEqual(client.exchange(host,port)['target'],600)
                client.exchange(host,port,(2,750))
                self.assertEqual(client.exchange(host,port)['target'],750)
                with self.assertRaisesRegex(RuntimeError,'exception 2'):client.exchange(host,port,(0,1))
                with socket.create_connection((host,port),timeout=3) as sock:
                    request=struct.pack('>HHHBBHH',42,0,6,1,3,2,1)
                    for byte in request:sock.sendall(bytes([byte]))
                    self.assertEqual(client.receive(sock,11),struct.pack('>HHHBBB H',42,0,5,1,3,2,750))
                    sock.sendall(struct.pack('>HHHBBHH',43,0,6,2,3,0,1))
                    self.assertEqual(client.receive(sock,9),struct.pack('>HHHBBB',43,0,3,2,131,11))
            finally:service.shutdown();thread.join()


class AssetsTests(unittest.TestCase):
    def test_catalog_matches_source_and_role_split(self):
        catalog=json.loads((ROOT/'DOCKERFILES/OT-LAB/catalog.json').read_text())
        self.assertEqual(catalog,assets.generate_catalog())
        ot=assets.local_plan('ot','a'*40);app=assets.local_plan('app','a'*40)
        self.assertTrue(any('/OT-WATER-TANK/' in r['source'] for r in ot['files']))
        self.assertFalse(any('/OT-FUXA/' in r['source'] for r in ot['files']))
        self.assertTrue(any('/OT-FUXA/' in r['source'] for r in app['files']))

    def test_downloads_are_pinned_checked_repeatable_and_preserve_custom_files(self):
        plan=assets.local_plan('ot','a'*40);calls=[]
        def fetch(url):
            calls.append(url)
            self.assertTrue(url.startswith(assets.RAW+'a'*40+'/'))
            return (ROOT.parent/url.split('/'+'a'*40+'/')[1]).read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'README.md').write_text('existing foundation')
            assets.install(plan,root,fetch)
            count=len(calls);assets.install(plan,root,fetch);self.assertEqual(len(calls),count)
            self.assertEqual((root/'README.md').read_text(),'existing foundation')
            target=root/'OT-WATER-TANK/compose.yaml';target.write_text('student changes')
            with self.assertRaisesRegex(ValueError,'Preserving'):assets.install(plan,root,fetch)
            self.assertEqual(target.read_text(),'student changes')

    def test_failed_checksums_do_not_replace_existing_files(self):
        plan=assets.local_plan('ot','a'*40)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with self.assertRaisesRegex(ValueError,'checksum'):assets.install(plan,root,lambda url:b'bad download')
            self.assertFalse((root/'.assets.json').exists())
            self.assertFalse((root/plan['files'][0]['target']).exists())

    def test_path_escape_and_symlinks_are_rejected(self):
        plan=assets.local_plan('ot','a'*40)
        plan['files'][0]['target']='../escape'
        with self.assertRaisesRegex(ValueError,'Unsafe'):assets.validate(plan)
        if sys.platform=='win32':return
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'OT-PROCESS').symlink_to(root,target_is_directory=True)
            with self.assertRaisesRegex(ValueError,'Symlink'):assets.install(assets.local_plan('ot','a'*40),root)

    def test_cloud_init_has_pinned_files_and_no_exercise_start(self):
        for folder,role in [('OT-SRV01','ot'),('APPSRV01','app')]:
            spec=importlib.util.spec_from_file_location('prepare_'+role,ROOT/folder/'prepare_userdata.py')
            module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            with tempfile.TemporaryDirectory() as tmp:
                output=Path(tmp)/'cloud.yaml';module.render(output)
                config=yaml.safe_load(output.read_text())
            entry=next(f for f in config['write_files'] if f['path'].endswith('/assets.json'))
            plan=json.loads(base64.b64decode(entry['content']))
            self.assertEqual(plan['role'],role);assets.validate(plan)
            self.assertNotIn('compose up',str(config['runcmd']))
            self.assertTrue(config['power_state']['condition'])


if __name__=='__main__':unittest.main()

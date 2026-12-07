"""Pinned downloads, complete publication and small capture-enabled userdata."""
import base64
import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import yaml

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'GUACVM'))
import prepare_install as renderer
import download_assets as delivery
import repair_snippet


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.source=(ROOT/'GUACVM/GUACVM_userdata.yaml').read_text(encoding='utf-8')
        with patch.object(renderer,'git_revision',return_value='a'*40):
            self.plan,_=renderer.asset_plan(self.source)

    def fetch(self,url):
        self.assertTrue(url.startswith(delivery.RAW+'a'*40+'/INSTALLFILES/GUACVM/'))
        return (ROOT/'GUACVM'/url.split('/INSTALLFILES/GUACVM/')[1]).read_bytes().replace(b'\r\n',b'\n')

    def test_bad_checksum_or_incomplete_download_never_replaces_any_file(self):
        for unavailable in (False,True):
            with self.subTest(unavailable=unavailable),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);file=root/'opt/guacamole/nginx/web/index.html'
                file.parent.mkdir(parents=True);file.write_text('existing portal')
                def bad(url):
                    if url.endswith('/nginx/web/app.js'):
                        if unavailable:raise OSError('network unavailable')
                        return b'wrong build'
                    return self.fetch(url)
                with contextlib.redirect_stdout(io.StringIO()),self.assertRaises((ValueError,OSError)):
                    delivery.install(self.plan,root,bad)
                self.assertEqual(file.read_text(),'existing portal')
                self.assertFalse((root/'etc/systemd/system/guac-nat.service').exists())

    def test_unsafe_targets_modes_and_digests_are_rejected(self):
        for name,value in [('target','/etc/passwd'),('target','/opt/guacamole/../private'),('target','/opt/guacamole/postgres-password'),('mode','0777')]:
            plan=copy.deepcopy(self.plan);next(iter(plan['files'].values()))[name]=value
            with self.assertRaises(ValueError):delivery.validate(plan)
        plan=copy.deepcopy(self.plan);plan['revision']='main'
        with self.assertRaises(ValueError):delivery.validate(plan)
        plan=copy.deepcopy(self.plan);plan['sha256']='0'*64
        with self.assertRaises(ValueError):delivery.validate(plan)

    def test_small_final_userdata_all_profiles_capture_and_no_capture(self):
        sys.path.insert(0,str(ROOT/'CAPTURE'));import host
        fake=dict(version=1,lab=1,guac_vmid=1001,switch_vmid=1901,switch_address='172.20.0.201')
        with tempfile.TemporaryDirectory() as tmp,patch.object(renderer,'git_revision',return_value='a'*40), \
             patch.object(host,'load',return_value=fake),patch.object(host,'capture_credentials',return_value=dict(private_key='fixture-private-key',known_hosts='fixture-host')),patch.object(host,'host_service'):
            rendered=renderer.render(self.source,1,list(renderer.TAGS),'agent')
            self.assertLess(len(rendered.encode()),64*1024)
            plain=yaml.safe_load(rendered)
            self.assertFalse(any(f['path'].startswith('/opt/cyberlab-capture') for f in plain['write_files']))
            path=Path(tmp)/'cloud.yaml';path.write_text(rendered,encoding='utf-8')
            host.render_guac(1,path);text=path.read_text(encoding='utf-8')
            self.assertLess(len(text.encode()),64*1024)
            cloud=yaml.safe_load(text)
            item=next(f for f in cloud['write_files'] if f['path']=='/opt/cyberlab-capture/bootstrap.py')
            code=base64.b64decode(item['content']).decode()
            self.assertLess(len(code),8192)
            self.assertIn('/opt/guacamole/capture/first_boot.py',code)
            self.assertNotIn('ThreadingHTTPServer',text)
            self.assertIn('download_assets.py',cloud['runcmd'][1])
            self.assertIn('set -eu',cloud['runcmd'][0])
            self.assertEqual(cloud['power_state']['condition'],'test -f /var/lib/cyberlab-guac-ready')
            print('GuacVM bytes: plain='+str(len(rendered.encode()))+', capture='+str(len(text.encode())))

    def test_downloaded_capture_module_and_all_runtime_dependencies_are_valid(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            root=Path(tmp);delivery.install(self.plan,root,self.fetch)
            for name in ('runtime.py','control.py','first_boot.py'):
                source=(root/'opt/guacamole/capture'/name).read_text()
                compile(source,name,'exec')
            module={};exec((root/'opt/guacamole/capture/first_boot.py').read_text(),module)
            files={name:(root/row['target'].lstrip('/')).read_text(encoding='utf-8') for name,row in self.plan['files'].items()}
            payload=module['payload']({'lab':1},{'private_key':'not-a-real-key'},files)
            self.assertIn('exercises.py',payload['api'])
            self.assertIn('capture-files.js',payload['web'])
            self.assertEqual(payload['config'],{'lab':1})


class RepairTests(unittest.TestCase):
    def test_existing_stopped_vm_preserves_selection_and_cloudinit_failure_rolls_back(self):
        for fail in (False,True):
            with self.subTest(fail=fail),tempfile.TemporaryDirectory() as tmp,patch.object(renderer,'git_revision',return_value='a'*40):
                path=Path(tmp)/'GUACVM_userdata_lab1.yaml'
                original=renderer.render((ROOT/'GUACVM/GUACVM_userdata.yaml').read_text(encoding='utf-8'),1,['GUACVM','WAZUH'])+'\n# old oversized content\n'+'#'*(1100*1024)
                path.write_bytes(original.encode());calls=[]
                def run(*args):
                    calls.append(args)
                    if args[:2]==('qm','status'):return 'status: stopped'
                    if args[:2]==('qm','config'):return 'name: lab1-guacvm\ncicustom: user=local:snippets/GUACVM_userdata_lab1.yaml'
                    if args[:2]==('pvesm','path'):return str(path.resolve())
                    if args[:3]==('qm','cloudinit','update'):
                        if fail:raise RuntimeError('fixture update failed')
                        return ''
                    raise AssertionError(args)
                if fail:
                    with self.assertRaises(RuntimeError):repair_snippet.repair(1001,1,run)
                    self.assertEqual(path.read_bytes(),original.encode())
                else:
                    with contextlib.redirect_stdout(io.StringIO()):repair_snippet.repair(1001,1,run)
                    self.assertLess(path.stat().st_size,64*1024)
                    cloud=yaml.safe_load(path.read_text(encoding='utf-8'))
                    item=next(f for f in cloud['write_files'] if f['path'].endswith('/installation-manifest.json'))
                    self.assertEqual(json.loads(base64.b64decode(item['content']))['components'],['GUACVM','WAZUH'])
                self.assertEqual(Path(str(path)+'.before-download-repair').read_bytes(),original.encode())
                self.assertFalse(any(c[:2] in [('qm','start'),('qm','destroy'),('qm','set')] for c in calls))

    def test_running_or_wrong_named_vm_is_rejected_without_writes(self):
        with self.assertRaisesRegex(ValueError,'stopped'):
            repair_snippet.repair(1001,1,lambda *a:'status: running')
        def wrong(*args):return 'status: stopped' if args[:2]==('qm','status') else 'name: lab1-other'
        with self.assertRaisesRegex(ValueError,'name'):repair_snippet.repair(1001,1,wrong)


if __name__=='__main__':unittest.main(verbosity=2)

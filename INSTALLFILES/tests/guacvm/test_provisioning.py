"""Fresh official Guacamole schema + selected per-VM profiles, no backup import."""
import base64
import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import io

sys.path.insert(0,str(Path(__file__).resolve().parent))
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'GUACVM'))
import prepare_install as renderer
from install_catalog import connections
import yaml
if os.environ.get('GUACVM_TEST_SCHEMA_FILE'):
    from test_connections import app,service,connect,fake_nat
    import provisioning


class ManifestTests(unittest.TestCase):
    def setUp(self):
        patcher=patch.object(renderer,'git_revision',return_value='a'*40)
        patcher.start();self.addCleanup(patcher.stop)

    def test_api_and_dependencies_download_together_from_one_revision(self):
        import download_assets
        source=(ROOT/'GUACVM/GUACVM_userdata.yaml').read_text(encoding='utf-8')
        rendered=renderer.render(source,16,list(renderer.TAGS))
        self.assertLess(len(rendered.encode()),renderer.MAX_USERDATA)
        cloud=yaml.safe_load(rendered)
        entry=next(f for f in cloud['write_files'] if f['path'].endswith('/assets.json'))
        plan=json.loads(base64.b64decode(entry['content']))
        self.assertEqual(plan['lab'],16)
        self.assertFalse(any(f['path'].startswith('/opt/guacamole/topology-api/') for f in cloud['write_files']))
        def fetch(url):
            self.assertTrue(url.startswith(download_assets.RAW+plan['revision']+'/INSTALLFILES/GUACVM/'))
            name=url.split('/INSTALLFILES/GUACVM/')[1]
            return (ROOT/'GUACVM'/name).read_bytes().replace(b'\r\n',b'\n')
        with tempfile.TemporaryDirectory() as tmp:
            with patch('builtins.print'):download_assets.install(plan,Path(tmp),fetch)
            api=Path(tmp)/'opt/guacamole/topology-api'
            for name in ('app.py','capture_api.py','capture_files.py','nat_client.py','connections.py','exercises.py'):
                self.assertEqual((api/name).read_bytes(),(ROOT/'GUACVM/topology-api'/name).read_bytes().replace(b'\r\n',b'\n'))
                compile((api/name).read_text(),name,'exec')
            compose=yaml.safe_load((Path(tmp)/'opt/guacamole/docker-compose.yml').read_text())
            self.assertEqual(compose['services']['topology-api']['environment']['GUACVM_LAB_ID'],'16')
            self.assertTrue((Path(tmp)/'etc/systemd/system/guac-nat-api.service').is_file())
        self.assertIn('download_assets.py',cloud['runcmd'][1])

    def test_missing_local_dependency_stops_before_rendering_a_partial_install(self):
        source=(ROOT/'GUACVM/GUACVM_userdata.yaml').read_text(encoding='utf-8')
        exists=Path.is_file
        def available(path):return False if path.name=='capture_files.py' else exists(path)
        with patch.object(Path,'is_file',available):
            with self.assertRaisesRegex(ValueError,'Missing local GuacVM asset: topology-api/capture_files.py'):
                renderer.bundle_assets(source)

    def test_older_template_still_gets_complete_api_plan(self):
        source=(ROOT/'GUACVM/GUACVM_userdata.yaml').read_text(encoding='utf-8')
        source='\n'.join(line for line in source.split('\n') if 'wget -O' not in line or '/capture_files.py' not in line)
        plan,_=renderer.asset_plan(source)
        self.assertIn('topology-api/capture_files.py',plan['files'])

    def test_each_vm_declares_its_own_connections(self):
        plan=renderer.manifest(16,list(renderer.TAGS),'agent')
        self.assertEqual({p['component'] for p in plan['profiles']},set(renderer.TAGS))
        records=connections(plan)
        self.assertTrue(any(r['body']['name']=='MrNobody Slave' for r in records))
        tpot=next(r for r in records if r['key']=='install-tpot-ssh')
        self.assertEqual(tpot['body']['port'],64295)
        mr=next(r for r in records if r['key']=='install-mrnobody-gui')
        self.assertEqual((mr['body']['protocol'],mr['body']['port']),('https',443))
        for vm in renderer.VMS:
            source=(ROOT/vm[3]).read_text(encoding='utf-8')
            profile=next(p for p in plan['profiles'] if p['component']==vm[0])
            if vm[0]=='OPNSENSE':
                source=(ROOT/'OPNSENSE/generate_config.sh').read_text(encoding='utf-8')
            elif vm[0]=='ANDROID01':
                # Its address is assigned by gateway DHCP. Sprint 1 access is
                # Proxmox Console, so do not invent a guest VNC/SSH service.
                source=(ROOT/'MOBILE/network.py').read_text(encoding='utf-8')
                self.assertEqual(profile['connections'],[])
                self.assertFalse(any(r['component']=='ANDROID01' for r in records))
            self.assertIn(profile['host'],source)

    def test_rendered_manifest_includes_base_and_only_selected_options_per_lab(self):
        source=(ROOT/'GUACVM/GUACVM_userdata.yaml').read_text(encoding='utf-8')
        for lab in (1,16):
            for selected in (list(renderer.BASE),list(renderer.BASE)+['WAZUH','MRNOBODY'],list(renderer.TAGS)):
                rendered=renderer.render(source,lab,selected,'agent')
                cloud=yaml.safe_load(rendered)
                f=next(f for f in cloud['write_files'] if f['path'].endswith('installation-manifest.json'))
                plan=json.loads(base64.b64decode(f['content']))
                self.assertEqual(set(plan['components']),set(selected));self.assertEqual(plan['lab'],lab)
                self.assertEqual(f['permissions'],'0600')
                self.assertNotIn('__GUACVM_',rendered)
                self.assertEqual({r['component'] for r in connections(plan)},set(selected)-{'ANDROID01'})

    def test_single_guacvm_uses_only_actual_same_lab_inventory(self):
        sonic = renderer.inventory_components([dict(name='lab1-sonicsw01'), dict(name='lab2-sonicsw01')], 1)
        self.assertEqual(set(sonic), {'GUACVM', 'SONIC'})
        selected=renderer.inventory_components([dict(name='lab1-KALI01'),dict(name='lab1-VULN-SRV01'),
            dict(name='lab2-WAZUH'),dict(name='lab16-APPSRV01')],1)
        self.assertEqual(set(selected),{'GUACVM','KALI01','VULNSRV01'})
        with self.assertRaises(ValueError): renderer.inventory_components([dict(name='lab1-guacvm')],1)

    def test_profiles_not_hardcoded_in_guacvm_and_invalid_manifest_rejected(self):
        plan=dict(version=1,lab=1,components=['NEWVM'],profiles=[dict(version=1,component='NEWVM',name='New VM',host='172.20.0.60',category='Linux',
            connections=[dict(key='gui',protocol='https',port=8443)])])
        row=connections(plan)[0]
        self.assertEqual((row['component'],row['body']['port']),('NEWVM',8443))
        broken=copy.deepcopy(plan);broken['profiles'][0]['connections'][0]['port']=True
        with self.assertRaises(ValueError): connections(broken)
        broken=copy.deepcopy(plan);broken['profiles']=[]
        with self.assertRaises(ValueError): connections(broken)

    def test_cached_snippet_backup_atomic_refresh_and_duplicate_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/'guest.yaml';output.write_text('original cached snippet',encoding='utf-8')
            argv=['prepare_install.py','--lab','1','--source',str(ROOT/'GUACVM/GUACVM_userdata.yaml'),'--output',str(output)]
            with patch.object(sys,'argv',argv),patch.object(renderer,'git_revision',return_value='a'*40),patch.object(renderer.subprocess,'run',return_value=SimpleNamespace(stdout='[]')),patch.dict(os.environ,
                    GUACVM_COMPONENTS=','.join(renderer.BASE),MRNOBODY_ROLE='master'),patch('sys.stdout',new_callable=io.StringIO) as log:
                renderer.main()
                first=output.read_text(encoding='utf-8')
                renderer.main()
                self.assertEqual(first,output.read_text(encoding='utf-8'))
                self.assertNotIn('Password1!',log.getvalue())
            self.assertEqual(Path(str(output)+'_bck').read_text(),'original cached snippet')
            if os.name!='nt':
                self.assertEqual(output.stat().st_mode & 0o777,0o600)
                self.assertEqual(Path(str(output)+'_bck').stat().st_mode & 0o777,0o600)
            with patch.object(sys,'argv',argv),patch.object(renderer.subprocess,'run',return_value=SimpleNamespace(stdout='[{"name":"lab1-GUACVM"}]')):
                with self.assertRaises(ValueError): renderer.main()
            self.assertEqual(first,output.read_text(encoding='utf-8'))


@unittest.skipUnless(os.environ.get('GUACVM_TEST_SCHEMA_FILE'),'Requires official clean schema fixture')
class ProvisioningTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        patcher=patch.dict(os.environ,dict(GUACVM_SEED_MODE='empty',GUACVM_LAB_ID='1',
            GUACVM_INSTALL_LOCK=self.temp.name+'/install.lock',CONNECTIONS_KEY_FILE=self.temp.name+'/key'))
        patcher.start();self.addCleanup(patcher.stop)
        self.db=patch.object(service,'database',connect);self.db.start();self.addCleanup(self.db.stop)
        self.nat=patch.object(service.nat_client,'call',side_effect=fake_nat).start();self.addCleanup(patch.stopall)
        with connect() as db:
            db.execute('DROP SCHEMA public CASCADE; CREATE SCHEMA public')
            db.execute(Path(os.environ['GUACVM_TEST_SCHEMA_FILE']).read_text(),prepare=False)
        app.config['TESTING']=True;self.client=app.test_client()

    def plan(self,options=()): return renderer.manifest(1,list(renderer.BASE)+list(options),'agent')
    def rows(self): return self.client.get('/api/vm-connections').get_json()['connections']

    def test_fresh_is_empty_before_manifest_with_schema_and_admin_retained(self):
        self.assertEqual(self.rows(),[])
        self.assertEqual(self.client.get('/api/sessions').get_json()['sessions'],[])
        with connect() as db:
            self.assertEqual(db.execute('SELECT count(*) AS n FROM guacamole_connection').fetchone()['n'],0)
            self.assertTrue(db.execute("SELECT 1 FROM guacamole_entity WHERE name='guacadmin'").fetchone())
            self.assertEqual(service.nat_client.desired(db,1),[])

    def test_base_and_optional_provisioning_idempotency_parameters_and_nat(self):
        plan=self.plan(['WAZUH','CLIENT01','MRNOBODY'])
        first=provisioning.reconcile(app,plan)
        self.assertEqual(first['errors'],[],first)
        rows=self.rows();self.assertEqual({r['component'] for r in rows},set(plan['components']))
        self.assertTrue(all(r['source']=='installer' for r in rows))
        self.assertTrue(any(r['name']=='MrNobody Slave' for r in rows))
        self.assertNotIn('TPOT',{r['component'] for r in rows})
        self.assertEqual(provisioning.reconcile(app,plan)['changed'],0)
        self.assertEqual(rows,self.rows())
        web=[r for r in rows if r['natManaged']]
        self.assertEqual(len({r['externalPort'] for r in web}),len(web))
        with connect() as db:
            rdp=next(r for r in rows if r['protocol']=='rdp')
            params={r['parameter_name']:r['parameter_value'] for r in db.execute('SELECT * FROM guacamole_connection_parameter WHERE connection_id=%s',(rdp['connectionId'],)).fetchall()}
            self.assertEqual(params['ignore-cert'],'true')
            self.assertEqual(params['hostname'],'172.20.0.15')

    def test_manual_edits_and_removals_are_never_resurrected_or_overwritten(self):
        plan=self.plan();self.assertEqual(provisioning.reconcile(app,plan)['errors'],[])
        row=next(r for r in self.rows() if r['key']=='install-kali01-ssh')
        body={k:v for k,v in row.items() if k in service.FIELDS};body['label']='My manual label'
        self.assertEqual(self.client.put('/api/vm-connections/'+row['key'],json=body,headers={'Idempotency-Key':'manual-edit'}).status_code,200)
        row=next(r for r in self.rows() if r['key']=='install-vulnsrv01-ssh')
        self.assertEqual(self.client.delete('/api/vm-connections/'+row['key'],json={'version':row['version']},headers={'Idempotency-Key':'manual-delete'}).status_code,200)
        self.assertEqual(provisioning.reconcile(app,plan)['errors'],[])
        rows=self.rows()
        self.assertEqual(next(r for r in rows if r['key']=='install-kali01-ssh')['label'],'My manual label')
        self.assertNotIn('install-vulnsrv01-ssh',{r['key'] for r in rows})

    def test_remove_and_reselect_only_owned_records_and_retrieve_new_ids(self):
        plan=self.plan(['WAZUH']);self.assertEqual(provisioning.reconcile(app,plan)['errors'],[])
        old=next(r for r in self.rows() if r['key']=='install-wazuh-ssh')['connectionId']
        self.assertEqual(provisioning.reconcile(app,self.plan())['errors'],[])
        self.assertFalse(any(r['component']=='WAZUH' for r in self.rows()))
        self.assertEqual(provisioning.reconcile(app,plan)['errors'],[])
        new=next(r for r in self.rows() if r['key']=='install-wazuh-ssh')['connectionId']
        self.assertNotEqual(old,new)
        with connect() as db:
            self.assertTrue(db.execute('SELECT 1 FROM guacamole_connection WHERE connection_id=%s',(new,)).fetchone())

    def test_helper_outage_retries_only_missing_web_records_and_lab_mismatch_fails(self):
        self.nat.side_effect=service.nat_client.NatError('Host unavailable')
        first=provisioning.reconcile(app,self.plan(['WAZUH']))
        self.assertEqual(first['state'],'pending');self.assertTrue(self.rows())
        self.nat.side_effect=fake_nat
        self.assertEqual(provisioning.reconcile(app,self.plan(['WAZUH']))['state'],'complete')
        wrong=self.plan();wrong['lab']=2
        with self.assertRaises(ValueError): provisioning.reconcile(app,wrong)


if __name__=='__main__': unittest.main(verbosity=2)

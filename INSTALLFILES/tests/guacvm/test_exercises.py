"""Exercise discovery, revision consistency and shared/offline cache contracts."""
import base64
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from flask import Flask

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'GUACVM/topology-api'))
sys.path.insert(0,str(ROOT/'GUACVM'))
import exercises as service
import exercise_metadata
import prepare_install


class Upstream:
    def __init__(self):
        self.revision='a'*40;self.clock=1000;self.offline=False;self.calls=[];self.removed=False
        self.metadata={'EXERCISES/TANK/README.md':dict(title='Water tank',category='OT',objectives=[])}
    def __call__(self,url):
        self.calls.append(url)
        if self.offline:raise OSError('network unavailable')
        if url.endswith('/git/ref/heads/main'):return json.dumps(dict(object=dict(sha=self.revision))).encode()
        if url.endswith('/git/trees/'+self.revision):return json.dumps(dict(tree=[dict(path='EXERCISES',type='tree',sha='c'*40)])).encode()
        if url.endswith('?recursive=1'):
            paths=['README.md','metadata.json','evil/README.md','BAD/../README.md']
            if not self.removed:paths.append('TANK/README.md')
            if self.revision=='b'*40:paths.append('TANK/ADVANCED/README.md')
            return json.dumps(dict(tree=[dict(path=p,type='blob',mode='120000' if p.startswith('evil') else '100644',size=50) for p in paths])).encode()
        if url.endswith('/metadata.json'):
            return json.dumps(dict(version=1,pages=self.metadata)).encode()
        if url.startswith(service.RAW+self.revision+'/EXERCISES/'):
            return ('# '+url.split('/EXERCISES/')[1]+' '+self.revision[0]).encode()
        raise AssertionError('Unexpected URL: '+url)


class ExerciseTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.up=Upstream();self.path=Path(self.temp.name)/'cache.json'
        self.library=service.Library(self.path,self.up,lambda:self.up.clock)
        self.app=Flask(__name__);self.app.register_blueprint(service.api)
        self.patcher=patch.object(service,'library',self.library);self.patcher.start();self.addCleanup(self.patcher.stop)
        self.client=self.app.test_client()

    def test_discovers_nested_pages_updates_content_and_removes_deleted_pages(self):
        first=self.client.get('/api/exercises').json
        self.assertEqual(len(first['pages']),2)
        self.assertEqual(next(p for p in first['pages'] if p['path'].endswith('TANK/README.md'))['title'],'Water tank')
        self.assertEqual(self.client.get('/api/exercises/page?path=EXERCISES/TANK/README.md').json['revision'],'a'*40)
        self.up.revision='b'*40;self.up.clock+=301
        second=self.client.get('/api/exercises').json
        self.assertTrue(any('/ADVANCED/' in p['path'] for p in second['pages']))
        page=self.client.get('/api/exercises/page?path=EXERCISES/TANK/README.md').json
        self.assertEqual(page['revision'],'b'*40);self.assertTrue(page['markdown'].endswith('b'))
        self.up.removed=True;self.up.revision='d'*40;self.up.clock+=301
        self.assertFalse(any(p['path']=='EXERCISES/TANK/README.md' for p in self.client.get('/api/exercises').json['pages']))
        self.assertEqual(self.client.get('/api/exercises/page?path=EXERCISES/TANK/README.md').status_code,404)

    def test_cache_survives_restart_and_reports_offline(self):
        self.library.catalogue();self.library.document('EXERCISES/TANK/README.md')
        self.up.clock+=301;self.up.offline=True
        second=service.Library(self.path,self.up,lambda:self.up.clock)
        self.assertTrue(second.catalogue()['stale'])
        result=second.document('EXERCISES/TANK/README.md')
        self.assertTrue(result['stale']);self.assertIn('a'*40,result['source'])
        before=len(self.up.calls);second.catalogue();self.assertEqual(len(self.up.calls),before)

    def test_missing_cache_is_clear_503_and_unknown_paths_never_fetch(self):
        self.up.offline=True
        self.assertEqual(self.client.get('/api/exercises').status_code,503)
        self.assertEqual(self.client.get('/api/exercises/page').status_code,503)
        before=len(self.up.calls)
        for path in ['../passwd','https://evil.test/a','EXERCISES/../../etc/README.md']:
            self.assertEqual(self.client.get('/api/exercises/page',query_string={'path':path}).status_code,404)
        self.assertEqual(len(self.up.calls),before)

    def test_curriculum_pairs_are_delivered_cached_and_optional(self):
        tags=[dict(stage='H3',subject='Network Security 1'),dict(stage='H5',subject='Information and Cybersecurity 5')]
        self.up.metadata['EXERCISES/TANK/README.md']['curriculum']=tags
        first=self.client.get('/api/exercises').json
        self.assertEqual(next(p for p in first['pages'] if p['title']=='Water tank')['curriculum'],tags)
        self.assertEqual(next(p for p in first['pages'] if p['title']=='Overview')['curriculum'],[])
        self.up.clock+=301;self.up.offline=True
        cached=service.Library(self.path,self.up,lambda:self.up.clock).catalogue()
        self.assertTrue(cached['stale'])
        self.assertEqual(next(p for p in cached['pages'] if p['title']=='Water tank')['curriculum'],tags)

    def test_invalid_curriculum_metadata_cannot_replace_cached_catalogue(self):
        self.library.catalogue()
        for invalid in ['H3',[None],[dict(stage=3,subject='Network')],
                        [dict(stage='H3',subject=['Network'])],
                        [dict(stage='H0',subject='Network')],[dict(stage='H3',subject='')],
                        [dict(stage='H3',subject='x'*101)],
                        [dict(stage='H3',subject='Network')]*31]:
            with self.subTest(invalid=invalid):
                self.up.revision='b'*40;self.up.clock+=301
                self.up.metadata['EXERCISES/TANK/README.md']['curriculum']=invalid
                cached=self.library.catalogue()
                self.assertTrue(cached['stale'])
                self.assertEqual(cached['revision'],'a'*40)

    def test_existing_cache_learns_tags_without_a_new_git_commit(self):
        self.library.catalogue()
        state=json.loads(self.path.read_text())
        for page in state['pages']:page.pop('curriculum')
        state.pop('metadataSchema',None)
        self.path.write_text(json.dumps(state))
        tag=dict(stage='H5',subject='Information and Cybersecurity 5')
        self.up.metadata['EXERCISES/TANK/README.md']['curriculum']=[tag]
        self.up.clock+=301
        upgraded=service.Library(self.path,self.up,lambda:self.up.clock).catalogue()
        self.assertEqual(upgraded['revision'],'a'*40)
        self.assertEqual(next(p for p in upgraded['pages'] if p['title']=='Water tank')['curriculum'],[tag])

    def test_throttled_shared_refresh_uses_one_ref_check_for_unchanged_commit(self):
        self.library.catalogue();before=len(self.up.calls)
        second=service.Library(self.path,self.up,lambda:self.up.clock)
        second.catalogue(True);self.assertEqual(len(self.up.calls),before)
        self.up.clock+=121;second.catalogue(True)
        self.assertEqual(len(self.up.calls),before+1)
        self.assertTrue(self.up.calls[-1].endswith('/git/ref/heads/main'))

    @unittest.skipIf(sys.platform=='win32','Production Linux file lock')
    def test_independent_workers_share_one_upstream_refresh(self):
        from concurrent.futures import ThreadPoolExecutor
        def slow(url):time.sleep(.02);return self.up(url)
        workers=[service.Library(self.path,slow,lambda:self.up.clock) for _ in range(2)]
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda worker:worker.catalogue(),workers))
        self.assertEqual(len(self.up.calls),5)
        self.assertEqual(results[0]['revision'],results[1]['revision'])

    def test_failed_new_page_returns_old_revision_with_warning(self):
        self.library.catalogue();self.library.document('EXERCISES/TANK/README.md')
        self.up.revision='b'*40;self.up.clock+=301;self.library.catalogue();self.up.offline=True
        result=self.library.document('EXERCISES/TANK/README.md')
        self.assertTrue(result['stale']);self.assertEqual(result['revision'],'a'*40)
        with self.assertRaisesRegex(RuntimeError,'not cached'):self.library.document('EXERCISES/TANK/ADVANCED/README.md')

    def test_truncated_or_oversize_tree_does_not_replace_good_catalogue(self):
        self.library.catalogue();self.up.clock+=301
        original=self.up.__call__
        def malformed(url):
            if '?recursive=1' in url:return b'{"truncated":true,"tree":[]}'
            return original(url)
        self.up.revision='b'*40;self.library.get=malformed
        result=self.library.catalogue();self.assertTrue(result['stale']);self.assertEqual(result['revision'],'a'*40)

    def test_all_content_metadata_links_and_bundled_assets_are_delivered(self):
        metadata=json.loads((ROOT.parent/'EXERCISES/metadata.json').read_text(encoding='utf-8'))
        discovered={p.relative_to(ROOT.parent).as_posix() for p in (ROOT.parent/'EXERCISES').rglob('README.md')}
        self.assertTrue(set(metadata['pages'])<=discovered)
        self.assertEqual(set(metadata['pages']),discovered)
        for name,item in metadata['pages'].items():
            self.assertEqual(item['objectives'],[])  # Legacy unscoped goals remain unused.
            if name=='EXERCISES/README.md':continue
            if item.get('placement')=='extra':
                self.assertEqual(item['curriculum'],[],name)
                self.assertTrue(item.get('placement_reason'),name)
            else:self.assertTrue(item['curriculum'],name)
            self.assertEqual(len({(t['stage'],t['subject']) for t in item['curriculum']}),len(item['curriculum']))
            for tag in item['curriculum']:
                self.assertIn(tag['stage'],('H3','H4','H5'))
                self.assertNotRegex(tag['subject'],r'[æøåÆØÅ]')
        exercise_metadata.annotate([dict(path=p) for p in discovered],metadata,strict=True)
        import re
        from urllib.parse import unquote
        for name in discovered:
            page=ROOT.parent/name
            for link in re.findall(r'\]\(([^)]+)\)',page.read_text(encoding='utf-8')):
                if '://' in link or link.startswith('#'):continue
                target=unquote(link.split('#',1)[0])
                self.assertTrue((page.parent/target).exists(),name+': '+link)
        cloud=prepare_install.bundle_assets((ROOT/'GUACVM/GUACVM_userdata.yaml').read_text(encoding='utf-8'))
        marker=next(line for line in cloud.splitlines() if line.startswith('# CYBERLAB_GUAC_ASSETS '))
        files=json.loads(base64.b64decode(marker.split(' ',2)[2]))['files']
        for name in ['topology-api/exercises.py','nginx/web/exercises.js','nginx/web/exercises.css','nginx/web/pages/exercises.html','nginx/web/vendor/marked.umd.js','nginx/web/vendor/purify.min.js']:
            self.assertIn(name,files)
        web=ROOT/'GUACVM/nginx/web'
        for page in [web/'index.html',*(web/'pages').glob('*.html')]:
            self.assertIn('/pages/exercises.html',page.read_text(encoding='utf-8'))
        for filename,digest in [('marked.umd.js','ab94b9fb8f0be18b3f0e3e25982653014149e36edde6a16367e327f10e273bdc'),('purify.min.js','a13be6d8a4a810f42894a3112b219d642e403146100afee22d923a0ae9476d64')]:
            self.assertEqual(hashlib.sha256((web/'vendor'/filename).read_bytes()).hexdigest(),digest)


    def test_sourced_goals_resolve_per_pair_and_reject_bad_progression(self):
        import copy
        meta=json.loads((ROOT.parent/'EXERCISES/metadata.json').read_text(encoding='utf-8'))
        pages=lambda:[dict(path=p) for p in meta['pages']]
        resolved=exercise_metadata.annotate(pages(),meta,strict=True)
        ssh=next(p for p in resolved if p['path']=='EXERCISES/PATH/LOG/LOG-001.05/README.md')
        self.assertTrue(any(t['stage']=='H3' and any(g['number']==6 and 'machine learning' in g['text'] for g in t['goals']) for t in ssh['curriculum']))
        self.assertEqual(ssh['progression']['required'],['EXERCISES/PATH/LOG/LOG-004.02/README.md'])
        for change in ('unknown_goal','wrong_pair','missing_knowledge','broken_link','self_link','cycle'):
            broken=copy.deepcopy(meta);item=broken['pages']['EXERCISES/PATH/LOG/LOG-001.05/README.md']
            if change=='unknown_goal':item['curriculum'][0]['goals']=[99]
            if change=='wrong_pair':item['curriculum'][0]['subject']='Application Security 3'
            if change=='missing_knowledge':item['progression'].pop('knowledge')
            if change=='broken_link':item['progression']['required']=['EXERCISES/MISSING/README.md']
            if change=='self_link':item['progression']['required']=['EXERCISES/PATH/LOG/LOG-001.05/README.md']
            if change=='cycle':broken['pages']['EXERCISES/PATH/LOG/LOG-004.02/README.md']['progression']['required']=['EXERCISES/PATH/LOG/LOG-001.05/README.md']
            with self.subTest(change=change),self.assertRaises(ValueError):
                exercise_metadata.annotate(pages(),broken,strict=True)

    def test_invalid_goal_refresh_preserves_previous_cached_revision(self):
        self.library.catalogue();self.up.clock+=301;self.up.revision='b'*40
        self.up.metadata['EXERCISES/TANK/README.md']['curriculum']=[dict(stage='H3',subject='Network Security 1',goals=[99],coverage='Read packets.')]
        result=self.library.catalogue()
        self.assertTrue(result['stale']);self.assertEqual(result['revision'],'a'*40)

    def test_extra_exercise_needs_reason_and_progression_but_no_forced_goals(self):
        import copy
        meta=json.loads((ROOT.parent/'EXERCISES/metadata.json').read_text(encoding='utf-8'))
        item=meta['pages']['EXERCISES/PATH/OT/OT-006.05/README.md']
        item.update(placement='extra',placement_reason='Optional enrichment without a direct curriculum claim.',curriculum=[])
        pages=lambda:[dict(path=p) for p in meta['pages']]
        result=exercise_metadata.annotate(pages(),meta,strict=True)
        extra=next(p for p in result if p['path']=='EXERCISES/PATH/OT/OT-006.05/README.md')
        self.assertEqual(extra['curriculum'],[]);self.assertEqual(extra['placement'],'extra')
        item['placement_reason']=''
        with self.assertRaises(ValueError):exercise_metadata.annotate(pages(),meta,strict=True)

    def test_publication_requires_a_danish_counterpart_for_every_exercise(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('validate_exercises',ROOT.parent/'EXERCISES/validate.py')
        validator=importlib.util.module_from_spec(spec);spec.loader.exec_module(validator)
        with tempfile.TemporaryDirectory() as directory:
            target=Path(directory);(target/'EXERCISES/PATH/DEFSEC/DEFSEC-001.01').mkdir(parents=True)
            (target/'EXERCISES/README.md').write_text('# Overview\n\n## Learning paths\n\n[Task](PATH/DEFSEC/DEFSEC-001.01/README.md)\n')
            (target/'EXERCISES/PATH/DEFSEC/DEFSEC-001.01/README.md').write_text('# Task')
            meta=dict(version=1,pages={'EXERCISES/README.md':{},'EXERCISES/PATH/DEFSEC/DEFSEC-001.01/README.md':dict(id='task',title_da='Opgave',placement='extra',placement_reason='Enrichment',curriculum=[],progression=dict(knowledge=['Basic IP'],required=[],recommended=[],next=[]))})
            file=target/'EXERCISES/metadata.json';file.write_text(json.dumps(meta))
            with self.assertRaises(ValueError):validator.validate(target)
            meta['pages']['EXERCISES/PATH/DEFSEC/DEFSEC-001.01/README.md']['notion_url']='https://www.notion.so/434b5effe0a881318c5ff0c2666965a8'
            file.write_text(json.dumps(meta))
            with self.assertRaisesRegex(ValueError,'preparation'):validator.validate(target)
            preparation='Select the required Ubuntu test VM, verify its assigned lab network, install the listed tools, start only the exercise service, check a normal response and reset the test files afterwards.'
            meta['pages']['EXERCISES/PATH/DEFSEC/DEFSEC-001.01/README.md']['preparation']={'en':preparation,'da':'Vælg den nødvendige Ubuntu-testmaskine, kontrollér dens labnetværk, installér de angivne værktøjer, start kun opgavens tjeneste, kontrollér et normalt svar og ryd testfilerne op bagefter.'}
            (target/'EXERCISES/PATH/DEFSEC/DEFSEC-001.01/README.md').write_text('# Task\n\n## CyberLab preparation\n\n'+preparation,encoding='utf-8')
            file.write_text(json.dumps(meta))
            with self.assertRaisesRegex(ValueError,'lab requirements'):validator.validate(target)
            requirements={'en':['Ubuntu test VM and guest-console access.'],'da':['Ubuntu-test-VM og adgang via gæstekonsol.']}
            meta['pages']['EXERCISES/PATH/DEFSEC/DEFSEC-001.01/README.md']['lab_requirements']=requirements
            block='## Lab requirements\n\n- '+requirements['en'][0]+'\n\n'
            (target/'EXERCISES/PATH/DEFSEC/DEFSEC-001.01/README.md').write_text('# Task\n\n'+block+'## CyberLab preparation\n\n'+preparation,encoding='utf-8')
            file.write_text(json.dumps(meta))
            with self.assertRaisesRegex(ValueError,'exercise code'):validator.validate(target)
            task=meta['pages']['EXERCISES/PATH/DEFSEC/DEFSEC-001.01/README.md']
            task.update(exercise_code='DEFSEC-001.01',difficulty='Easy',summary='DEFSEC-001.01 · Synthetic task')
            doc=target/'EXERCISES/PATH/DEFSEC/DEFSEC-001.01/README.md'
            doc.write_text('# Task\n\n**Exercise code:** DEFSEC-001.01\n\n'+block+'## CyberLab preparation\n\n'+preparation,encoding='utf-8')
            file.write_text(json.dumps(meta));self.assertEqual(len(validator.validate(target)),2)
            task['difficulty']='Hard';file.write_text(json.dumps(meta))
            with self.assertRaisesRegex(ValueError,'difficulty differ'):validator.validate(target)
            task['difficulty']='Easy';file.write_text(json.dumps(meta))
            requirements['da']=[];file.write_text(json.dumps(meta))
            with self.assertRaisesRegex(ValueError,'lab requirements'):validator.validate(target)
            requirements['da']=['Ubuntu-test-VM og adgang via gæstekonsol.'];file.write_text(json.dumps(meta))
            (target/'EXERCISES/PATH/DEFSEC/DEFSEC-001.01/README.md').write_text('# Task',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'differ'):validator.validate(target)


    def test_learning_paths_require_complete_valid_membership_or_a_reason(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('validate_paths',ROOT.parent/'EXERCISES/validate.py')
        validator=importlib.util.module_from_spec(spec);spec.loader.exec_module(validator)
        meta={'pages':{'EXERCISES/README.md':{},'EXERCISES/A/README.md':{},'EXERCISES/B/README.md':{}}}
        overview='# Overview\n\n## Learning paths\n\n[A](A/README.md) [B](B/README.md)\n\n## Other\n'
        validator.validate_learning_paths(meta,overview)
        # A link elsewhere in the catalogue cannot hide missing path membership.
        missing=overview.replace('[B](B/README.md)','')+'[B](B/README.md)\n'
        with self.assertRaisesRegex(ValueError,'Missing learning-path membership'):
            validator.validate_learning_paths(meta,missing)
        with self.assertRaisesRegex(ValueError,'Unknown learning-path exercise link'):
            validator.validate_learning_paths(meta,overview.replace('B/README.md','TYPO/README.md'))
        with self.assertRaisesRegex(ValueError,'Missing Learning paths section'):
            validator.validate_learning_paths(meta,'# Overview')
        item=meta['pages']['EXERCISES/B/README.md']
        item['learning_path_exclusion_reason']='Standalone assessment outside the guided practice sequences.'
        validator.validate_learning_paths(meta,missing)
        with self.assertRaisesRegex(ValueError,'both listed.*and excluded'):
            validator.validate_learning_paths(meta,overview)
        for invalid in ['', 'Later', 42, 'x'*501]:
            item['learning_path_exclusion_reason']=invalid
            with self.assertRaisesRegex(ValueError,'Invalid learning-path exclusion reason'):
                validator.validate_learning_paths(meta,missing)


if __name__=='__main__':unittest.main(verbosity=2)

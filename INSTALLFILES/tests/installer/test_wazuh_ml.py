"""Offline ML provisioning tests: no Wazuh host, downloads or service changes."""
import base64
import copy
import gzip
import hashlib
import importlib.util
import json
import os
import subprocess
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import brotli
import yaml

ROOT = Path(__file__).resolve().parents[2]
LIBRARY = ROOT / 'TESTFILES/WAZUH-DETECTION'


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


detectors = load('detector_import', LIBRARY / 'install-detector.py')
ml = load('wazuh_ml', ROOT / 'WAZUH/wazuh_ml.py')
renderer = load('wazuh_userdata', ROOT / 'WAZUH/prepare_userdata.py')


class FakeClient:
    def __init__(self, existing=None, documents=1):
        self.calls = []
        self.existing = existing
        self.documents = documents

    def request(self, method, path, body=None, **kwargs):
        self.calls.append((method, path, body))
        if path == '/':
            return {'version': {'number': '3.6.0'}}
        if path == '/_plugins/_anomaly_detection/stats':
            return {'detector_count': 0, 'nodes': {}}
        if path == '/_cat/plugins?format=json':
            return [{'component': 'opensearch-anomaly-detection', 'version': '3.6.0.0'}]
        if '/_count?' in path:
            return {'count': self.documents, '_shards': {'failed': 0}}
        if path.endswith('/_search'):
            return {'hits': {'hits': self.existing or []}}
        if path == detectors.API and method == 'POST':
            if not self.documents:
                raise detectors.DetectionError('Indexer HTTP 400: no document is found in the indices')
            self.existing = [{'_id': 'prepared-id', '_source': copy.deepcopy(body)}]
            return {'_id': 'prepared-id'}
        raise AssertionError('Unexpected API call: ' + path)


class DetectionTests(unittest.TestCase):
    def setUp(self):
        self.config = detectors.render_template(LIBRARY / 'ssh-auth-volume/detector.json', 'vulnsrv01')

    def test_create_with_source_data_without_fixed_agent_id_never_starts(self):
        client = FakeClient()
        self.assertEqual(detectors.ensure_detector(client, self.config), ('prepared-id', True))
        self.assertEqual(detectors.ensure_detector(client, self.config), ('prepared-id', False))
        self.assertEqual(sum(p == detectors.API for _, p, _ in client.calls), 1)
        self.assertFalse(any('_start' in p or '_stop' in p for _, p, _ in client.calls))
        self.assertNotIn('001', json.dumps(self.config))
        self.assertEqual(self.config['indices'], ['wazuh-events-v5-system-activity'])
        self.assertNotIn('findings', json.dumps(self.config))

    def test_empty_source_is_pending_and_real_api_failures_are_not_swallowed(self):
        client = FakeClient(documents=0)
        self.assertEqual(detectors.ensure_detector(client, self.config), (None, False))
        self.assertEqual(detectors.ensure_detector(client, self.config, check_only=True), (None, False))
        self.assertFalse(any(p == detectors.API for _, p, _ in client.calls))
        with patch.object(client, 'request', side_effect=detectors.DetectionError('Indexer HTTP 403')):
            with self.assertRaisesRegex(detectors.DetectionError, '403'):
                detectors.ensure_detector(client, self.config)
        client.documents = 1
        self.assertEqual(detectors.ensure_detector(client, self.config), ('prepared-id', True))

    def test_host_rendering_and_injection_rejected(self):
        config = detectors.render_template(LIBRARY / 'ssh-auth-volume/detector.json', 'another-host')
        self.assertIn('another-host', json.dumps(config))
        for host in ('', 'bad"host', 'host/other', ' host'):
            with self.assertRaises(detectors.DetectionError):
                detectors.render_template(LIBRARY / 'ssh-auth-volume/detector.json', host)

    def test_normalized_query_is_idempotent_and_drift_is_not_overwritten(self):
        old = copy.deepcopy(self.config)
        old['feature_attributes'][0]['feature_id'] = 'server-generated'
        clauses = old['filter_query']['bool']['filter']
        clauses[0]['term']['wazuh.agent.host.hostname'] = {'value': 'vulnsrv01', 'boost': 1.0}
        clauses[1]['match_phrase']['process.name'] = {'query': 'sshd', 'slop': 0, 'boost': 1.0}
        old['filter_query']['bool']['adjust_pure_negative'] = True
        client = FakeClient([{'_id': 'kept-id', '_source': old}])
        self.assertEqual(detectors.ensure_detector(client, self.config), ('kept-id', False))
        old['filter_query']['bool']['filter'].append({'term': {'event.outcome': 'failure'}})
        with self.assertRaises(detectors.DetectionError):
            detectors.ensure_detector(client, self.config)
        self.assertFalse(any(p == detectors.API for _, p, _ in client.calls))

    def test_missing_check_and_duplicates_fail_without_writes(self):
        client = FakeClient()
        with self.assertRaises(detectors.DetectionError):
            detectors.ensure_detector(client, self.config, check_only=True)
        client.existing = [{'_id': str(i), '_source': self.config} for i in range(2)]
        with self.assertRaises(detectors.DetectionError):
            detectors.ensure_detector(client, self.config)
        self.assertFalse(any(p == detectors.API for _, p, _ in client.calls))


class ProvisionTests(unittest.TestCase):
    @unittest.skipIf(os.name == 'nt', 'POSIX mode bits and service identities')
    def test_dashboard_plugin_is_readable_under_private_bootstrap_umask(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            plugin = root / 'plugins/anomalyDetectionDashboards'
            # Reproduce the root installer inheriting the bootstrap umask 077.
            old_mask = os.umask(0o077)
            try:
                plugin.mkdir(parents=True)
                (plugin / 'public').mkdir()
                file = plugin / 'public/plugin.js'
                file.write_text('public plugin code')
            finally:
                os.umask(old_mask)
            # Packaged parent directories are accessible; only the plugin is private.
            root.chmod(0o755); plugin.parent.chmod(0o755)
            probe = ['python3', '-c', 'from pathlib import Path; print(Path(__import__("sys").argv[1]).read_text())', str(file)]
            if os.geteuid() == 0:
                denied = subprocess.run(probe, user='nobody', group='nogroup', capture_output=True)
                self.assertNotEqual(denied.returncode, 0)
            with patch.object(ml, 'DASHBOARD', root):
                with self.assertRaisesRegex(ml.SetupError, 'permissions need repair'):
                    ml.dashboard_plugin_permissions(check_only=True)
                self.assertTrue(ml.dashboard_plugin_permissions())
                self.assertFalse(ml.dashboard_plugin_permissions())
                ml.dashboard_plugin_permissions(check_only=True)
            self.assertEqual(plugin.stat().st_mode & 0o777, 0o755)
            self.assertEqual(file.stat().st_mode & 0o777, 0o644)
            if os.geteuid() == 0:
                allowed = subprocess.run(probe, user='nobody', group='nogroup', capture_output=True)
                self.assertEqual(allowed.returncode, 0, allowed.stderr)
            self.assertEqual(os.umask(old_mask), old_mask)

    def test_archive_version_and_required_dependencies(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            indexer = root / 'indexer'
            dashboard = root / 'dashboard'
            (indexer / 'modules/lang-painless').mkdir(parents=True)
            for dependency in ('opensearch-job-scheduler', 'opensearch-security'):
                path = indexer / 'plugins' / dependency / 'plugin-descriptor.properties'
                path.parent.mkdir(parents=True)
                path.write_text('opensearch.version=3.6.0\n')
            (dashboard / 'src/plugins/data').mkdir(parents=True)
            (dashboard / 'src/plugins/data/opensearch_dashboards.json').write_text('{"id":"data"}')
            backend, frontend = root / 'backend.zip', root / 'frontend.zip'
            with ZipFile(backend, 'w') as archive:
                archive.writestr('plugin-descriptor.properties',
                                 'name=opensearch-anomaly-detection\nversion=3.6.0.0\nopensearch.version=3.6.0\n')
            with ZipFile(frontend, 'w') as archive:
                archive.writestr('opensearch-dashboards/plugin/opensearch_dashboards.json', json.dumps({
                    'id': 'anomalyDetectionDashboards', 'version': '3.6.0.0',
                    'opensearchDashboardsVersion': '3.6.0', 'requiredPlugins': ['data']}))
            with patch.object(ml, 'INDEXER', indexer), patch.object(ml, 'DASHBOARD', dashboard):
                ml.check_archives(backend, frontend)
                (dashboard / 'src/plugins/data/opensearch_dashboards.json').unlink()
                with self.assertRaisesRegex(ml.SetupError, 'Missing Dashboard dependencies'):
                    ml.check_archives(backend, frontend)

    def test_complete_setup_repeat_and_health_never_start_detector(self):
        client = FakeClient(documents=0)
        importer = type('Importer', (), {
            'Client': lambda *args: client,
            'admin_password': lambda: 'fixture',
            'render_template': detectors.render_template,
            'ensure_detector': detectors.ensure_detector,
            'DetectionError': detectors.DetectionError,
        })
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            dashboard = root / 'dashboard'
            dashboard.mkdir()
            (dashboard / 'package.json').write_text('{"version":"3.6.0"}')
            share = root / 'share'
            (share / 'ssh-auth-volume').mkdir(parents=True)
            shutil_template = LIBRARY / 'ssh-auth-volume/detector.json'
            (share / 'ssh-auth-volume/detector.json').write_bytes(shutil_template.read_bytes())
            lock = json.loads((ROOT / 'WAZUH/ml-assets.json').read_text())
            for asset in lock['assets'].values():
                asset['sha256'] = ml.digest(b'fixture')
            (share / 'assets.json').write_text(json.dumps(lock))
            config = root / 'config.json'
            config.write_text(json.dumps({'enabled': True, 'target_host': 'vulnsrv01'}))
            cache = root / 'cache'
            cache.mkdir()
            def download(name, *args):
                path = cache / name
                path.write_bytes(b'fixture')
                return path
            def run(command, **kwargs):
                if command[0].endswith('opensearch-plugin'):
                    descriptor = root / 'indexer/plugins/opensearch-anomaly-detection/plugin-descriptor.properties'
                    descriptor.parent.mkdir(parents=True)
                    descriptor.write_text('version=3.6.0.0\n')
                elif command[0].endswith('opensearch-dashboards-plugin'):
                    manifest = dashboard / 'plugins/anomalyDetectionDashboards/opensearch_dashboards.json'
                    manifest.parent.mkdir(parents=True)
                    manifest.write_text('{"version":"3.6.0.0","opensearchDashboardsVersion":"3.6.0"}')
            with patch.object(ml, 'CONFIG', config), patch.object(ml, 'SHARE', share), \
                 patch.object(ml, 'STATE', root / 'state'), patch.object(ml, 'DASHBOARD', dashboard), \
                 patch.object(ml, 'INDEXER', root / 'indexer'), patch.object(ml, 'CACHE', cache), \
                 patch.object(ml, 'UNIT_DIR', root / 'units'), \
                 patch.object(ml, 'load_importer', return_value=importer), \
                 patch.object(ml.subprocess, 'check_output', return_value='5.0.0-1'), \
                 patch.object(ml, 'download', side_effect=download), \
                 patch.object(ml, 'dashboard_plugin_permissions',
                              side_effect=(lambda **kw: False) if os.name == 'nt' else ml.dashboard_plugin_permissions), \
                 patch.object(ml, 'check_archives'), patch.object(ml, 'patch_dashboard', return_value=False), \
                 patch.object(ml, 'run', side_effect=run) as commands:
                ml.provision()
                installs = [call for call in commands.call_args_list
                            if call.args[0][0].endswith(('opensearch-plugin', 'opensearch-dashboards-plugin'))]
                self.assertEqual(len(installs), 2)
                self.assertTrue(all(call.kwargs.get('umask') == 0o022 for call in installs))
                self.assertTrue((root / 'state/setup.complete').is_file())
                self.assertTrue((root / 'state/ssh-detector.pending').is_file())
                self.assertFalse((root / 'state/ssh-detector-id').exists())
                self.assertFalse(any(p == detectors.API for _, p, _ in client.calls))
                ml.provision(check_only=True)
                ml.retry_detector()  # Still empty: stays pending, no plugin/service operations.
                client.documents = 1
                ml.retry_detector()
                self.assertFalse((root / 'state/ssh-detector.pending').exists())
                first_calls = commands.call_count
                ml.provision()
                self.assertEqual(commands.call_count, first_calls)
                ml.provision(check_only=True)
            self.assertEqual((root / 'state/ssh-detector-id').read_text(), 'prepared-id\n')
            self.assertEqual(sum(p == detectors.API for _, p, _ in client.calls), 1)
            self.assertFalse(any('_start' in p or '_stop' in p for _, p, _ in client.calls))

    def test_pending_health_requires_retry_and_api_errors_remain_failures(self):
        client = FakeClient(documents=0)
        config = {'target_host': 'vulnsrv01'}
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch.object(ml, 'SHARE', LIBRARY), patch.object(ml, 'STATE', root), \
                 patch.object(ml, 'UNIT_DIR', root / 'units'), patch.object(ml, 'run') as commands:
                with self.assertRaisesRegex(ml.SetupError, 'without a pending'):
                    ml.prepare_detector(detectors, client, config, check_only=True)
                ml.prepare_detector(detectors, client, config)
                self.assertIn('ConditionPathExists=', (root / 'units/wazuh5x-detector-prepare.service').read_text())
                self.assertIn('OnUnitActiveSec=1min', (root / 'units/wazuh5x-detector-prepare.timer').read_text())
                ml.prepare_detector(detectors, client, config, check_only=True)
                self.assertIn(unittest.mock.call(['systemctl', 'is-active', '--quiet',
                                                  'wazuh5x-detector-prepare.timer']), commands.call_args_list)
                with patch.object(client, 'request', side_effect=detectors.DetectionError('Indexer HTTP 400 for POST')):
                    with self.assertRaisesRegex(ml.SetupError, 'HTTP 400'):
                        ml.prepare_detector(detectors, client, config)

    def test_self_contained_userdata_and_optout(self):
        for enabled in (False, True):
            text = renderer.render(ROOT, enabled, 'vulnsrv01')
            self.assertNotIn('__WAZUH_', text)
            config = yaml.safe_load(text)
            payloads = {e['path']: e for e in config['write_files']}
            for path, entry in payloads.items():
                if entry.get('encoding') == 'b64':
                    decoded = base64.b64decode(entry['content'])
                    if path.endswith(('.py', 'wazuh5x-ml')):
                        compile(decoded, path, 'exec')
            settings = json.loads(base64.b64decode(payloads['/etc/cyberlab/wazuh-ml.json']['content']))
            self.assertEqual(settings, {'enabled': enabled, 'target_host': 'vulnsrv01'})
            bootstrap = payloads['/usr/local/sbin/wazuh5x-bootstrap']['content']
            self.assertLess(bootstrap.index('wazuh5x-ml setup'), bootstrap.index('touch /var/lib/wazuh5x/bootstrap.complete'))
            self.assertNotIn('/_start', bootstrap)

    def test_checksum_failures_never_publish_asset(self):
        with tempfile.TemporaryDirectory() as temporary:
            data = b'official-fixture'
            class Response:
                def __enter__(self):
                    import io
                    return io.BytesIO(data)
                def __exit__(self, *args):
                    pass
            asset = {'url': 'https://official.test/a.zip', 'sha256': hashlib.sha256(data).hexdigest()}
            with patch.object(ml.urllib.request, 'urlopen', return_value=Response()) as get:
                path = ml.download('a.zip', asset, Path(temporary))
                self.assertEqual(path.read_bytes(), data)
                ml.download('a.zip', asset, Path(temporary))
                self.assertEqual(get.call_count, 1)
            path.write_bytes(b'corrupt-cache')
            with patch.object(ml.urllib.request, 'urlopen', return_value=Response()):
                repaired = ml.download('a.zip', asset, Path(temporary))
                self.assertEqual(repaired.read_bytes(), data)
                bad = dict(asset, sha256='0' * 64)
                with self.assertRaises(ml.SetupError):
                    ml.download('bad.zip', bad, Path(temporary))
                self.assertFalse((Path(temporary) / 'bad.zip').exists())
                self.assertFalse(list(Path(temporary).glob('.*')))

    def test_url_patch_all_browser_encodings_and_repeat(self):
        old = b'function isWazuhPreRelease(){return/^(alpha|beta)/i.test(eO.stage)}'
        new = old.replace(b'alpha|beta', b'alpha|beta|rc')
        patch_spec = {'path': 'test.js', 'sha256': ml.digest(old), 'old': old.decode(), 'new': new.decode()}
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            file = root / 'test.js'
            file.write_bytes(old)
            Path(str(file) + '.gz').write_bytes(gzip.compress(old))
            Path(str(file) + '.br').write_bytes(brotli.compress(old))
            with patch.object(ml, 'DASHBOARD', root), patch.object(ml, 'STATE', root / 'state'):
                with self.assertRaises(ml.SetupError):
                    ml.patch_dashboard(patch_spec, check_only=True)
                self.assertTrue(ml.patch_dashboard(patch_spec))
                self.assertFalse(ml.patch_dashboard(patch_spec))
                ml.patch_dashboard(patch_spec, check_only=True)
                self.assertEqual(file.read_bytes(), new)
                self.assertEqual(gzip.decompress(Path(str(file) + '.gz').read_bytes()), new)
                self.assertEqual(brotli.decompress(Path(str(file) + '.br').read_bytes()), new)
                file.write_bytes(b'unknown-release')
                with self.assertRaises(ml.SetupError):
                    ml.patch_dashboard(patch_spec)
                self.assertEqual(file.read_bytes(), b'unknown-release')

    def test_optout_still_fixes_agent_flow_without_ml(self):
        importer = type('Importer', (), {'Client': lambda *a: FakeClient(), 'admin_password': lambda: 'fixture'})
        lock = json.loads((ROOT / 'WAZUH/ml-assets.json').read_text())
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            share = root / 'share'
            share.mkdir()
            (share / 'assets.json').write_text(json.dumps(lock))
            config = root / 'config.json'
            config.write_text(json.dumps({'enabled': False, 'target_host': 'vulnsrv01'}))
            (root / 'package.json').write_text('{"version":"3.6.0"}')
            with patch.object(ml, 'CONFIG', config), patch.object(ml, 'SHARE', share), \
                 patch.object(ml, 'STATE', root / 'state'), patch.object(ml, 'DASHBOARD', root), \
                 patch.object(ml, 'load_importer', return_value=importer), \
                 patch.object(ml.subprocess, 'check_output', return_value='5.0.0-1'), \
                 patch.object(ml, 'download') as download, \
                 patch.object(ml, 'patch_dashboard', return_value=False) as patch_ui, \
                 patch.object(ml, 'run') as run:
                ml.provision()
                self.assertEqual(download.call_count, 1)
                self.assertIn('wazuh-agent', download.call_args.args[0])
                patch_ui.assert_called_once()
                run.assert_not_called()


if __name__ == '__main__':
    unittest.main()

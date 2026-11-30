"""MRN-01 P02/P03 parity, isolation, secret lifetime and cancellation regressions."""
import importlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import unittest
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[2] / 'TESTFILES/ATTACKER-V2'
sys.path.insert(0, str(BASE / 'web'))
from remote_job_spec import WEB, ACCESS, phase_parameters
from master_jobs import Jobs, validate_job, _LEASES, _LEASE_LOCK
from master_registry import Conflict, Unauthorized
from agent_client import AgentConfig
from agent_jobs import Worker


class Batch(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.jobs = Jobs(self.root / 'master/registry.sqlite3')
        self.token = self.jobs.issue('slave-1')
        self.jobs.register('slave-1', self.token, 'Slave')
        self.config = AgentConfig('https://master.test', 'slave-1', 'Slave', self.token, lab_mode=True)
        self.params = {'target': '192.168.50.10', 'protocol': 'ssh', 'port': 22, 'username': 'student'}
        self.secret = {'password': 'runtime-only-unique-secret'}

    def enqueue(self, key='request', operation=ACCESS, parameters=None, credentials=None):
        return self.jobs.enqueue('slave-1', key, operation,
            self.params if parameters is None else parameters,
            self.secret if credentials is None and operation == ACCESS else credentials)

    def worker(self, run, config=None):
        sender = SimpleNamespace(post=lambda kind, job_report: self.jobs.exchange('slave-1', self.token, job_report))
        return Worker(config or self.config, self.root/'journal/state.sqlite3', sender=sender, phase_run=run)

    def test_same_catalogue_fields_all_local_p03_protocols_and_strict_private_inputs(self):
        for protocol in ('ssh', 'rdp', 'winrm-http'):
            self.assertEqual(phase_parameters(ACCESS, dict(self.params, protocol=protocol))['protocol'], protocol)
        self.assertEqual(phase_parameters(WEB, {'target':'192.168.50.10', 'port':'8080'})['port'], 8080)
        for change in ({'target':'8.8.8.8'}, {'target':'host.test'}, {'port':True}, {'port':65536},
                       {'protocol':'shell'}, {'command':'id'}, {'password':'hidden'}, {'dry_run':'false'}):
            with self.subTest(change=change), self.assertRaises((ValueError, TypeError)):
                phase_parameters(ACCESS, dict(self.params, **change))

    def test_queue_and_history_never_store_credentials_and_delivery_is_agent_scoped(self):
        job = self.enqueue()
        self.assertEqual(self.enqueue(), job)
        with self.assertRaises(Conflict):
            self.enqueue(credentials={'password':'different'})
        other = self.jobs.issue('slave-2')
        self.jobs.register('slave-2', other, 'Other')
        self.assertIsNone(self.jobs.exchange('slave-2', other, None)['job'])
        with self.assertRaises(Unauthorized):
            self.jobs.exchange('slave-2', other, {'job_id':job['job_id'], 'status':'running'})
        delivery = self.jobs.exchange('slave-1', self.token, None)['job']
        validate_job(delivery, 'slave-1')
        self.assertEqual(delivery['credentials'], self.secret)
        self.assertNotIn('credentials', self.jobs.inspect(job['job_id']))
        self.assertNotIn('credentials', self.jobs.history()[0])
        for file in self.jobs.path.parent.iterdir():
            self.assertNotIn(self.secret['password'].encode(), file.read_bytes())

    def test_worker_runs_same_payload_once_and_requires_matching_evidence(self):
        seen = []
        def run(config, ident, operation, parameters, **kw):
            seen.append((operation, parameters, kw['credentials']))
            kw['record']('PHASE_JOB_COMPLETE', verified=True, report_id=ident)
            return 0
        job = self.enqueue()
        worker = self.worker(run)
        worker.step(); worker.step()
        self.assertEqual(self.jobs.inspect(job['job_id'])['status'], 'succeeded')
        self.assertEqual(seen, [(ACCESS, phase_parameters(ACCESS, self.params), self.secret)])
        self.assertNotIn((str(self.jobs.path.resolve()), job['job_id']), _LEASES)
        job = self.enqueue('missing-evidence')
        self.worker(lambda *a, **kw:0).step()
        self.assertEqual(self.jobs.inspect(job['job_id'])['status'], 'failed')

    def test_restart_lease_loss_and_agent_lab_mode_fail_without_execution(self):
        for mode in ('master-restart', 'protected-agent'):
            job = self.enqueue(mode)
            if mode == 'master-restart':
                with _LEASE_LOCK:
                    _LEASES.pop((str(self.jobs.path.resolve()), job['job_id']))
            worker = self.worker(lambda *a, **kw:self.fail('Must not execute'),
                replace(self.config, lab_mode=mode != 'protected-agent'))
            worker.step()
            self.assertEqual(self.jobs.inspect(job['job_id'])['status'], 'failed')

    def test_stop_cancels_adapter_and_uncertain_restart_never_replays(self):
        job = self.enqueue()
        stopped = threading.Event()
        def run(*args, **kw):
            self.jobs.inspect(job['job_id'], stop=True)
            kw['stop'].wait(5)
            stopped.set()
            return 1
        self.worker(run).step()
        self.assertTrue(stopped.is_set())
        self.assertEqual(self.jobs.inspect(job['job_id'])['status'], 'stopped')
        job = self.enqueue('restart')
        worker = self.worker(lambda *a, **kw:self.fail('No replay'))
        self.jobs.exchange('slave-1', self.token, None)
        worker.remember(job['job_id'], 'running')
        worker.step()
        self.assertEqual(self.jobs.inspect(job['job_id'])['status'], 'failed')

    def test_api_preserves_protocol_and_runtime_password_without_echo(self):
        from flask import Flask
        from master_admin import install_admin_auth
        from master_api import install_master_api
        from deployment_config import DeploymentConfig
        config = DeploymentConfig('master', '', 'loaded', True, True)
        app = Flask(__name__)
        install_master_api(app, lambda:config, self.jobs.path)
        install_admin_auth(app, lambda:config, registry_path=self.jobs.path)
        client = app.test_client()
        session = client.get('/api/master/admin/session', base_url='https://master.test')
        headers = {'Origin':'https://master.test', 'X-CSRF-Token':session.json['csrf']}
        for number, protocol in enumerate(('ssh', 'rdp', 'winrm-http')):
            body = dict(agent_id='slave-1', request_key='protocol-'+str(number), operation=ACCESS,
                        parameters=dict(self.params, protocol=protocol), credentials=self.secret)
            denied = client.post('/api/master/admin/phase-jobs', base_url='https://master.test', json=body)
            self.assertEqual(denied.status_code, 403)
            response = client.post('/api/master/admin/phase-jobs', base_url='https://master.test', headers=headers, json=body)
            self.assertEqual(response.status_code, 200, response.json)
            self.assertNotIn(self.secret['password'], response.get_data(as_text=True))
            self.assertEqual(response.json['job']['parameters']['protocol'], protocol)
            self.jobs.inspect(response.json['job']['job_id'], True)

    def test_actual_authenticated_polling_carries_maximum_unicode_runtime_password(self):
        from flask import Flask
        from master_api import install_master_api
        from deployment_config import DeploymentConfig
        from agent_client import AgentTransport
        from werkzeug.serving import make_server
        app = Flask(__name__)
        install_master_api(app, lambda:DeploymentConfig('master', '', 'loaded', True, True), self.jobs.path)
        server = make_server('127.0.0.1', 0, app, threaded=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        config = replace(self.config, master_url='http://localhost:'+str(server.server_port), lab_http=True)
        password = '\U0001f512' * 4096
        job = self.enqueue(credentials={'password':password})
        def execute(config, ident, operation, parameters, **kw):
            self.assertEqual(kw['credentials']['password'], password)
            kw['record']('PHASE_JOB_COMPLETE', verified=True, report_id=ident)
            return 0
        Worker(config, self.root/'http-journal/state.sqlite3', sender=AgentTransport(config), phase_run=execute).step()
        self.assertEqual(self.jobs.inspect(job['job_id'])['status'], 'succeeded')

    def test_shared_local_p03_rdp_keeps_password_out_of_argv(self):
        from access_pipeline import local_auth
        from unittest.mock import Mock
        invoke = Mock(return_value=SimpleNamespace(returncode=0, stdout=b'', stderr=b''))
        with patch('access_pipeline.shutil.which', return_value='/fixture/xfreerdp'):
            result = local_auth(dict(target='192.168.50.10', port=3389, protocol='rdp', username='Administrator'),
                {'MRNOBODY_RUN_MODE':'standalone', 'MRNOBODY_PASSWORD':self.secret['password']}, invoke=invoke)
        self.assertTrue(result['authenticated'])
        self.assertNotIn(self.secret['password'], repr(invoke.call_args.args))
        self.assertIn('/from-stdin:force', invoke.call_args.args[0])
        self.assertEqual(invoke.call_args.kwargs['input'], (self.secret['password']+'\n').encode())


class Installed(unittest.TestCase):
    setUp = Batch.setUp
    enqueue = Batch.enqueue
    worker = Batch.worker
    def fixture(self):
        base = self.root/'installed'
        shutil.copytree(BASE, base, ignore=shutil.ignore_patterns('__pycache__'))
        for file in base.rglob('*.sh'):
            file.write_text(file.read_text())
            file.chmod(0o755)
        defaults = base/'config/defaults.conf'
        defaults.write_text(defaults.read_text().replace('/opt/nordic-attack', str(base)))
        (base/'bin').mkdir()
        (base/'venv/bin').mkdir(parents=True)
        (base/'venv/bin/python').symlink_to(sys.executable)
        tools = {
            'timeout':'#!/bin/sh\nexit 0\n',
            'curl':'#!/bin/sh\ncase "$*" in *http_code*) printf 200;; *-I*) printf "Server: fixture\\r\\n";; *) printf "<title>Offline</title>";; esac\n',
            'sshpass':'#!/bin/sh\ntest "$SSHPASS" = "runtime-only-unique-secret" || exit 5\nprintf "NORDIC_ACCESS_OK\\nLinux\\nlab-host\\n"\n',
            'ip':'#!/bin/sh\nexit 0\n'}
        for name, source in tools.items():
            (base/'bin'/name).write_text(source)
            (base/'bin'/name).chmod(0o755)
        with patch.dict(os.environ, NORDIC_BASE_DIR=str(base)):
            sys.modules.pop('app', None)
            module = importlib.import_module('app')
        return base, module

    @unittest.skipUnless(os.name == 'posix', 'Installed shell/process tests require Linux')
    def test_actual_local_api_runner_report_worker_and_report_sync_for_both_phases(self):
        from remote_phases import run_phase
        from agent_client import collect_report_metadata, read_report_snapshot
        base, module = self.fixture()
        for operation, parameters in ((WEB, {'target':'192.168.50.10', 'port':8080}), (ACCESS, self.params)):
            job = self.enqueue(operation, operation, parameters)
            def run(*args, **kwargs):
                return run_phase(*args, **kwargs, module=module)
            with patch.dict(os.environ, NORDIC_BASE_DIR=str(base), PATH=str(base/'bin')+os.pathsep+os.environ['PATH']):
                self.worker(run).step()
            self.assertEqual(self.jobs.inspect(job['job_id'])['status'], 'succeeded', (base/'logs/campaign.log').read_text())
            snapshot = read_report_snapshot(job['job_id'], base/'reports')
            self.jobs.sync_reports('slave-1', self.token, collect_report_metadata(base/'reports'))
            # Verify exact evidence format with the existing ingestion validation.
            from master_registry import validate_snapshot
            validate_snapshot(job['job_id'], snapshot)
            self.jobs.transfer_report('slave-1', self.token, job['job_id'], snapshot)
            self.assertIn(job['job_id'], json.dumps(self.jobs.read_report('slave-1', job['job_id'])))
            self.assertNotIn(self.secret['password'], json.dumps(snapshot))
            for file in (base/'logs').rglob('*'):
                if file.is_file():
                    self.assertNotIn(self.secret['password'], file.read_text())

    @unittest.skipUnless(os.name == 'posix', 'Installed shell/process tests require Linux')
    def test_dry_run_has_local_preview_semantics_and_never_contacts_tools(self):
        from remote_phases import run_phase
        base, module = self.fixture()
        for name in ('curl', 'sshpass'):
            (base/'bin'/name).write_text('#!/bin/sh\necho forbidden > "' + str(base/'unexpected') + '"\nexit 99\n')
        for operation, parameters in ((WEB, {'target':'192.168.50.10'}), (ACCESS, self.params)):
            job = self.enqueue(operation, operation, dict(parameters, dry_run=True), {})
            with patch.dict(os.environ, NORDIC_BASE_DIR=str(base), PATH=str(base/'bin')+os.pathsep+os.environ['PATH']):
                self.worker(lambda *args, **kw:run_phase(*args, **kw, module=module)).step()
            self.assertEqual(self.jobs.inspect(job['job_id'])['status'], 'succeeded')
            self.assertFalse((base/'unexpected').exists())
            self.assertFalse((base/'reports'/(job['job_id']+'.json')).exists())

    @unittest.skipUnless(os.name == 'posix', 'Owned process groups require Linux')
    def test_real_adapter_timeout_removes_scanner_children(self):
        from remote_phases import run_phase
        from execution import process_identity
        base, module = self.fixture()
        (base/'bin/sshpass').write_text('#!/bin/sh\necho $$ > "' + str(base/'child.pid') + '"\nsleep 30\n')
        job = self.enqueue()
        with patch.dict(os.environ, NORDIC_BASE_DIR=str(base), PATH=str(base/'bin')+os.pathsep+os.environ['PATH']):
            rc = run_phase(self.config, job['job_id'], ACCESS, self.params, credentials=self.secret,
                stop=threading.Event(), record=lambda *a, **kw:self.fail('Timeout cannot succeed'), limit=2, module=module)
        self.assertEqual(rc, 1)
        self.assertIsNone(process_identity(int((base/'child.pid').read_text())))


if __name__ == '__main__':
    unittest.main()

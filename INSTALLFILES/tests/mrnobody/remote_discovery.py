"""MRN-01 queue/worker/API contracts and real P01 runner with offline tools."""
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'TESTFILES/ATTACKER-V2'
sys.path.insert(0, str(BASE/'web'))
from master_jobs import Jobs, OPERATION, validate_job
from remote_job_spec import DISCOVERY, discovery_parameters
from remote_discovery import run_discovery
from agent_jobs import Worker
from agent_client import AgentConfig
from master_registry import Conflict


class Discovery(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.jobs = Jobs(self.root/'master/registry.sqlite3')
        self.token = self.jobs.issue('slave-1')
        self.jobs.register('slave-1', self.token, 'Slave')
        self.config = AgentConfig('https://master.test', 'slave-1', 'Slave', self.token)

    def enqueue(self, key='request-1', subnet='192.168.50.0/28'):
        return self.jobs.enqueue('slave-1', key, DISCOVERY, {'subnet':subnet})

    def worker(self, discover):
        sender = SimpleNamespace(post=lambda kind, job_report: self.jobs.exchange('slave-1', self.token, job_report))
        return Worker(self.config, self.root/'journal/state.sqlite3', sender=sender, discover=discover)

    def test_parameters_reject_commands_paths_public_oversized_and_noncanonical_networks(self):
        for value in ({}, {'subnet':'10.0.0.0/24', 'command':'id'}, {'subnet':['10.0.0.0/24']},
                      {'subnet':'8.8.8.0/24'}, {'subnet':'0.0.0.0/0'}, {'subnet':'10.0.0.0/23'},
                      {'subnet':'10.0.0.1/24'}, {'subnet':'127.0.0.1/32'}, {'subnet':'10.0.0.0/24;id'},
                      {'subnet':'::1/128'}, {'subnet':'10.0.0.1'}, {'subnet':' 10.0.0.0/24'}):
            with self.subTest(value=value), self.assertRaises((ValueError, TypeError)):
                discovery_parameters(value)
        self.assertEqual(discovery_parameters({'subnet':'10.0.0.1/32'}), {'subnet':'10.0.0.1/32'})

    def test_idempotence_binds_operation_and_parameters_and_never_restarts(self):
        job = self.enqueue()
        self.assertEqual(self.enqueue(), job)
        with self.assertRaises(Conflict):
            self.enqueue(subnet='192.168.51.0/28')
        with self.assertRaises(Conflict):
            self.jobs.enqueue('slave-1', 'request-1')
        self.jobs.inspect(job['job_id'], stop=True)
        self.assertEqual(self.enqueue()['status'], 'stopped')
        self.assertEqual(job['incident_id'], job['job_id'])
        validate_job(job, 'slave-1')
        for extra in ({'parameters':{'subnet':'10.0.0.0/24', 'script':'/bin/sh'}},
                      {'deadline':'180'}, {'incident_id':'MRN-other'}, {'operation':'shell'}):
            with self.assertRaises((ValueError, TypeError)):
                validate_job(dict(job, **extra), 'slave-1')

    def test_explicit_31_and_32_hosts_are_retained_but_24_broadcasts_are_excluded(self):
        from access_pipeline import scoped_hosts
        state = self.root/'state'
        state.mkdir()
        env = {'NORDIC_BASE_DIR':str(self.root), 'NORDIC_STATE_DIR':str(state),
               'NORDIC_INCIDENT_ID':'MRN-single-host'}
        for subnet, addresses, expected in (
                ('10.0.0.1/32', ['10.0.0.1'], ['10.0.0.1']),
                ('10.0.0.0/31', ['10.0.0.0','10.0.0.1'], ['10.0.0.0','10.0.0.1']),
                ('10.0.0.0/24', ['10.0.0.0','10.0.0.1','10.0.0.255'], ['10.0.0.1'])):
            (state/'networks.json').write_text(json.dumps({'incident_id':env['NORDIC_INCIDENT_ID'],
                                                          'networks':[{'network':subnet}]}))
            self.assertEqual([row['ip'] for row in scoped_hosts(env, {'hosts':[{'ip':ip} for ip in addresses]})], expected)

    def test_existing_p11_wire_shape_and_database_migration_are_preserved(self):
        fixed = self.jobs.enqueue('slave-1', 'legacy')
        self.assertEqual(set(fixed), {'job_id','agent_id','operation','status','stop_requested'})
        self.jobs.inspect(fixed['job_id'], True)
        with self.jobs._db(write=True) as db:
            db.execute('ALTER TABLE execution_jobs DROP COLUMN parameters')
            db.execute('ALTER TABLE execution_jobs DROP COLUMN operation')
        self.assertEqual(self.jobs.inspect(fixed['job_id'])['operation'], OPERATION)
        self.assertEqual(self.enqueue()['operation'], DISCOVERY)

    def test_success_requires_report_evidence_and_journal_prevents_replay(self):
        calls = []
        def discover(config, ident, parameters, **kwargs):
            calls.append(ident)
            kwargs['record']('P01_JOB_COMPLETE', verified=True, report_id=ident)
            self.assertLessEqual(kwargs['limit'], 100)
            return 0
        job = self.enqueue()
        worker = self.worker(discover)
        worker.step(); worker.step()
        self.assertEqual(calls, [job['job_id']])
        self.assertEqual(self.jobs.inspect(job['job_id'])['status'], 'succeeded')
        other = self.enqueue('missing-evidence')
        self.worker(lambda *args, **kwargs:0).step()
        self.assertEqual(self.jobs.inspect(other['job_id'])['status'], 'failed')

    def test_restart_uncertainty_and_expired_deadline_do_not_execute(self):
        job = self.enqueue()
        worker = self.worker(lambda *args, **kwargs:self.fail('Uncertain job must not execute'))
        self.jobs.exchange('slave-1', self.token, None)
        worker.remember(job['job_id'], 'running')
        worker.step()
        self.assertEqual(self.jobs.inspect(job['job_id'])['status'], 'failed')
        for delay in (175, 181):
            job = self.enqueue('expired-'+str(delay))
            worker = self.worker(lambda *args, **kwargs:self.fail('Late/expired job must not execute'))
            worker.clock = lambda:time.time()+delay
            worker.step()
            self.assertEqual(self.jobs.inspect(job['job_id'])['status'], 'failed')

    def test_stop_and_transport_loss_cancel_the_active_adapter(self):
        from agent_client import RetryableAgentError
        for lost in (False, True):
            job = self.enqueue('lost' if lost else 'stop')
            cancelled = threading.Event()
            def discover(*args, **kwargs):
                if not lost:
                    self.jobs.inspect(job['job_id'], True)
                kwargs['stop'].wait(5)
                if kwargs['stop'].is_set():
                    cancelled.set()
                return 1
            worker = self.worker(discover)
            exchange = worker.exchange
            count = [0]
            def send(report=None):
                count[0] += 1
                if lost and count[0] == 3:
                    raise RetryableAgentError('Fixture connection lost')
                return exchange(report)
            worker.exchange = send
            if lost:
                with self.assertRaises(RetryableAgentError):
                    worker.step()
                worker.exchange = exchange
                worker.step()
            else:
                worker.step()
            self.assertTrue(cancelled.is_set())
            self.assertEqual(self.jobs.inspect(job['job_id'])['status'], 'failed' if lost else 'stopped')

    def fixture(self, slow=False):
        base = self.root/'runtime'
        (base/'scripts').mkdir(parents=True)
        (base/'config').mkdir()
        (base/'bin').mkdir()
        shutil.copytree(BASE/'web', base/'web', ignore=shutil.ignore_patterns('__pycache__'))
        for name in ('run-phase.sh', '01-discovery.sh'):
            target = base/'scripts'/name
            target.write_text((BASE/'scripts'/name).read_text())
            target.chmod(0o755)
        config = (BASE/'config/defaults.conf').read_text().replace('/opt/nordic-attack', str(base))
        (base/'config/defaults.conf').write_text(config)
        (base/'bin/ip').write_text('#!/bin/sh\necho "2: eth0 inet 10.99.0.3/24 scope global eth0"\n')
        (base/'bin/nmap').write_text('#!/bin/sh\n'
            + 'test "$NMAP_UNPRIVILEGED" = 1 || exit 90\n'
            + 'test "$MRNOBODY_AUTO" = 0 || exit 91\n'
            + 'printf "%s\\n" "$*" >> "' + str(base/'nmap-calls') + '"\n'
            + ('echo $$ > "' + str(base/'child.pid') + '"\nsleep 30\n' if slow else '')
            + 'echo "# No hosts in offline fixture"\n')
        for tool in ('ip', 'nmap'):
            (base/'bin'/tool).chmod(0o755)
        return base

    @unittest.skipUnless(os.name == 'posix' and shutil.which('bash'), 'Real process groups require Linux')
    def test_real_installed_p01_runner_report_shared_lock_and_no_auto_networks(self):
        base = self.fixture()
        job = self.enqueue()
        receipt = {}
        with patch.dict(os.environ, PATH=str(base/'bin')+os.pathsep+os.environ['PATH'], MRNOBODY_AUTO='1',
                        MRNOBODY_SUBNET='10.99.0.0/24', MRNOBODY_PASSWORD='never-inherit'):
            result = run_discovery(self.config, job['job_id'], job['parameters'], stop=threading.Event(),
                record=lambda event, **fields:receipt.update(fields), base=base)
        self.assertEqual(result, 0, (base/'logs/remote-jobs'/(job['job_id']+'.log')).read_text())
        self.assertEqual(receipt, {'report_id':job['job_id'], 'verified':True})
        calls = (base/'nmap-calls').read_text()
        self.assertIn('192.168.50.0/28', calls)
        self.assertNotIn('10.99.0.0/24', calls)
        report = json.loads((base/'reports'/(job['job_id']+'.json')).read_text())
        self.assertEqual(report['phase_id'], '01')
        self.assertNotIn('never-inherit', json.dumps(report))
        import fcntl
        from planning_api import BusyError
        with (base/'runtime/execution.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaises(BusyError):
                run_discovery(self.config, 'MRN-job-'+'b'*32, job['parameters'],
                    stop=threading.Event(), record=lambda *args, **kwargs:None, base=base)

    @unittest.skipUnless(os.name == 'posix' and shutil.which('bash'), 'Real process groups require Linux')
    def test_runtime_timeout_kills_owned_process_group(self):
        base = self.fixture(slow=True)
        job = self.enqueue()
        with patch.dict(os.environ, PATH=str(base/'bin')+os.pathsep+os.environ['PATH']):
            started = time.monotonic()
            result = run_discovery(self.config, job['job_id'], job['parameters'], stop=threading.Event(),
                record=lambda *args, **kwargs:self.fail('Timed-out execution cannot claim report success'),
                base=base, limit=2)
        self.assertEqual(result, 1)
        self.assertLess(time.monotonic()-started, 13)
        from execution import process_identity
        self.assertIsNone(process_identity(int((base/'child.pid').read_text())))

    @unittest.skipUnless(os.name == 'posix' and shutil.which('openssl'), 'Local TLS fixture requires Linux/openssl')
    def test_real_tls_polling_execution_and_existing_report_transfer(self):
        import subprocess
        from flask import Flask
        from werkzeug.serving import make_server
        from master_api import install_master_api
        from deployment_config import DeploymentConfig
        import agent_client
        from agent_client import AgentTransport
        base = self.fixture()
        subprocess.run(['openssl','req','-x509','-nodes','-newkey','rsa:2048','-days','1',
            '-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost',
            '-keyout',str(self.root/'server.key'),'-out',str(self.root/'server.crt')],
            check=True, capture_output=True)
        app = Flask(__name__)
        install_master_api(app, lambda:DeploymentConfig('master', '', 'loaded'), self.jobs.path)
        server = make_server('127.0.0.1', 0, app, threaded=True,
            ssl_context=(str(self.root/'server.crt'), str(self.root/'server.key')))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        config = AgentConfig('https://localhost:'+str(server.server_port), 'slave-1', 'Slave',
                             self.token, str(self.root/'server.crt'))
        sender = AgentTransport(config)
        job = self.enqueue()
        adapter = lambda *args, **kwargs:run_discovery(*args, **kwargs, base=base)
        worker = Worker(config, self.root/'tls-journal/state.sqlite3', sender=sender, discover=adapter)
        with patch.dict(os.environ, PATH=str(base/'bin')+os.pathsep+os.environ['PATH']):
            worker.step()
        self.assertEqual(self.jobs.inspect(job['job_id'])['status'], 'succeeded')
        metadata = agent_client.collect_report_metadata(base/'reports')
        snapshot = agent_client.read_report_snapshot(job['job_id'], base/'reports')
        with patch.object(agent_client, 'collect_report_metadata', return_value=metadata), \
                patch.object(agent_client, 'read_report_snapshot', return_value=snapshot):
            sender.sync_reports()
        transferred = self.jobs.read_report('slave-1', job['job_id'])
        self.assertIn(job['job_id'], json.dumps(transferred))
        self.assertNotIn(self.token, json.dumps(transferred))


class API(unittest.TestCase):
    def setUp(self):
        from flask import Flask
        from master_admin import install_admin_auth
        from master_api import install_master_api
        from deployment_config import DeploymentConfig
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = Jobs(Path(self.temp.name)/'master/registry.sqlite3')
        self.token = self.store.issue('slave-1')
        self.store.register('slave-1', self.token, 'Slave')
        self.config = DeploymentConfig('master', '', 'loaded', True, True)
        self.app = Flask(__name__)
        install_master_api(self.app, lambda:self.config, self.store.path)
        install_admin_auth(self.app, lambda:self.config, registry_path=self.store.path)
        self.client = self.app.test_client()
        state = self.client.get('/api/master/admin/session', base_url='https://master.test')
        self.headers = {'X-CSRF-Token':state.json['csrf'], 'Origin':'https://master.test'}
        self.body = dict(agent_id='slave-1', request_key='web-discovery', parameters={'subnet':'10.0.0.0/28'})

    def post(self, body=None, headers=None):
        return self.client.post('/api/master/admin/phase-jobs', base_url='https://master.test',
            json=self.body if body is None else body, headers=self.headers if headers is None else headers)

    def test_bound_origin_csrf_roles_and_strict_operation_schema(self):
        self.assertEqual(self.post(headers={}).status_code, 403)
        self.assertEqual(self.post(headers=dict(self.headers, Origin='https://evil.test')).status_code, 403)
        self.assertEqual(self.post(dict(self.body, command='id')).status_code, 400)
        self.assertEqual(self.post(dict(self.body, parameters={'subnet':'8.8.8.0/24'})).status_code, 400)
        self.assertEqual(self.post(dict(self.body, operation='shell')).status_code, 400)
        job = self.post().json['job']
        self.assertEqual(self.post().json['job']['job_id'], job['job_id'])
        self.assertEqual(self.post(dict(self.body, parameters={'subnet':'10.0.1.0/28'})).status_code, 409)
        self.assertNotIn(self.token, json.dumps(job))
        self.assertNotIn('request_key', job)
        from dataclasses import replace
        self.config = replace(self.config, role='agent')
        self.assertEqual(self.post().status_code, 404)

    def test_protected_master_requires_existing_operator_authentication(self):
        from dataclasses import replace
        self.config = replace(self.config, lab_http=False, lab_mode=False)
        self.assertIn(self.post().status_code, {401, 503})
        self.assertEqual(self.store.history(), [])


if __name__ == '__main__':
    unittest.main()

"""Per-Agent history, global queue bounds and embedded-template contracts."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT/'TESTFILES/ATTACKER-V2'
sys.path.insert(0, str(BASE/'web'))
from master_jobs import Jobs
from master_admin import install_admin_auth
from master_api import install_master_api
from deployment_config import DeploymentConfig
from flask import Flask


class History(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = Jobs(Path(self.temp.name)/'master/registry.sqlite3')
        for ident in ('alpha', 'beta'):
            token = self.store.issue(ident)
            self.store.register(ident, token, ident)
        self.app = Flask(__name__)
        deployment = lambda:DeploymentConfig('master', '', 'loaded', True, True)
        install_master_api(self.app, deployment, self.store.path)
        install_admin_auth(self.app, deployment, registry_path=self.store.path)
        self.client = self.app.test_client()

    def test_filter_precedes_limit_and_other_agents_active_job_remains_visible(self):
        alpha = self.store.enqueue('alpha', 'alpha-old')
        self.store.inspect(alpha['job_id'], True)
        for index in range(55):
            job = self.store.enqueue('beta', 'beta-'+str(index))
            self.store.inspect(job['job_id'], True)
        active = self.store.enqueue('beta', 'active-beta')
        result = self.client.get('/api/master/admin/jobs?agent_id=alpha').json
        self.assertEqual([job['job_id'] for job in result['jobs']], [alpha['job_id']])
        self.assertEqual(result['active_job']['job_id'], active['job_id'])
        self.assertEqual(len(self.store.history()), 50)
        self.assertNotIn('request_key', str(result))
        self.assertNotIn('credential_hash', str(result))

    def test_filter_schema_and_nonmaster_boundaries(self):
        for query in ('agent_id=alpha&agent_id=beta', 'agent_id=../bad', 'other=alpha'):
            self.assertEqual(self.client.get('/api/master/admin/jobs?'+query).status_code, 400)
        self.assertEqual(self.client.post('/api/master/admin/jobs?agent_id=alpha', json={}).status_code, 403)

    def test_real_index_has_one_master_workspace_and_no_standalone_sidebar_link(self):
        import app as web
        from unittest.mock import patch
        for role in ('master', 'agent', 'standalone'):
            config = DeploymentConfig(role, '', 'loaded', role != 'standalone', role != 'standalone')
            with patch.object(web, 'DEPLOYMENT_CONFIG', config):
                html = web.app.test_client().get('/').get_data(as_text=True)
            self.assertEqual(html.count('id="masterJobWorkspace"'), int(role == 'master'))
            navigation = html.split('<nav class="sidebar-nav"', 1)[1].split('</nav>', 1)[0]
            self.assertNotIn('/master/admin', navigation)
            self.assertNotIn('Master job control', navigation)


def serve():
    """Disposable real app/registry. Job submissions only enqueue; no worker runs."""
    import master_api
    import master_admin
    from unittest.mock import Mock
    from werkzeug.serving import make_server
    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory)
        database = base/'master/registry.sqlite3'
        api, auth = master_api.install_master_api, master_admin.install_admin_auth
        master_api.install_master_api = lambda app, deployment:api(app, deployment, database)
        master_admin.install_admin_auth = lambda app, deployment:auth(app, deployment, registry_path=database)
        import app as web
        web.DEPLOYMENT_CONFIG = DeploymentConfig('master', '', 'loaded', True, True)
        web.BASE_DIR = base
        web.CONFIG_FILE = BASE/'config/defaults.conf'
        web.SCRIPT_DIR = BASE/'scripts'; web.SCENARIO_DIR = BASE/'scenarios'
        web.STATE_DIR = base/'state'; web.LOG_DIR = base/'logs'
        web.launch = Mock(side_effect=AssertionError('No target execution in UI tests'))
        store = Jobs(database)
        for ident in ('alpha', 'beta', 'offline'):
            token = store.issue(ident)
            store.register(ident, token, ident)
        with store._db(write=True) as db:
            db.execute("UPDATE agents SET last_seen_at=0 WHERE agent_id='offline'")
        server = make_server('127.0.0.1', 0, web.app, threaded=True)
        print(f'AGENTS_JOBS_URL=http://127.0.0.1:{server.server_port}', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    if '--serve' in sys.argv:
        serve()
    else:
        unittest.main()

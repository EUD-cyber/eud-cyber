"""Role-specific help, navigation and fresh-install distribution contracts."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'TESTFILES/ATTACKER-V2'
sys.path.insert(0, str(BASE / 'web'))
import app as web
from deployment_config import DeploymentConfig


def configuration(role):
    return DeploymentConfig(role, '', 'loaded', role != 'standalone', role != 'standalone')


class Help(unittest.TestCase):
    def test_role_guides_are_separate_english_pages_with_one_menu_link(self):
        for role in ('master', 'agent', 'standalone'):
            with self.subTest(role=role), patch.object(web, 'DEPLOYMENT_CONFIG', configuration(role)), \
                    patch.object(web, 'launch') as launch:
                client = web.app.test_client()
                page = client.get('/help').get_data(as_text=True)
                self.assertIn('<html lang="en">', page)
                self.assertIn('MrNobody MASTER' if role == 'master' else 'MrNobody SLAVE', page)
                self.assertNotIn('MrNobody SLAVE' if role == 'master' else 'MrNobody MASTER', page)
                if role == 'standalone':
                    self.assertIn('This installation is Standalone.', page)
                self.assertIn('X-Forwarded-Proto https', page)
                self.assertIn('proxy_set_header Host $http_host;', page)
                self.assertEqual(client.get('/').get_data(as_text=True).count('href="/help"'), 1)
                self.assertEqual(client.post('/help', json={}).status_code, 403 if role != 'standalone' else 405)
                launch.assert_not_called()

    def test_slave_guide_matches_all_active_gui_technique_names(self):
        source = (BASE / 'web/templates/help_slave.html').read_text()
        for script in (BASE / 'scripts').glob('[0-9][0-9]-*.sh'):
            metadata = web.read_attack_metadata(script)
            if metadata.get('ATTACK_ID') in web.ACTIVE_PHASE_IDS:
                self.assertIn('P' + metadata['ATTACK_ID'] + ' · ' + metadata['ATTACK_NAME'], source)

    def test_fresh_install_downloads_all_template_dependencies(self):
        import yaml
        config = yaml.safe_load((ROOT / 'MRNOBODY/mrnobody_userdata.yaml').read_text())
        installer = next(x['content'] for x in config['write_files'] if x['path'] == '/usr/local/sbin/install-mrnobody')
        for name in ('help_base.html', 'help_master.html', 'help_slave.html'):
            self.assertIn('"web/templates/' + name + '"', installer)
            self.assertIn('"$INSTALL_DIR/web/templates/' + name + '"', installer)

    def test_help_obeys_invalid_deployment_boundary(self):
        with patch.object(web, 'DEPLOYMENT_CONFIG', DeploymentConfig(config_status='invalid')):
            self.assertEqual(web.app.test_client().get('/help').status_code, 503)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--serve':
        from werkzeug.serving import make_server
        with tempfile.TemporaryDirectory() as directory:
            web.DEPLOYMENT_CONFIG = configuration(sys.argv[2])
            web.BASE_DIR = Path(directory)
            web.CONFIG_FILE = BASE / 'config/defaults.conf'
            web.SCRIPT_DIR = BASE / 'scripts'
            web.SCENARIO_DIR = BASE / 'scenarios'
            web.STATE_DIR = Path(directory) / 'state'
            web.LOG_DIR = Path(directory) / 'logs'
            web.launch = Mock(side_effect=AssertionError('Help must never execute a job'))
            server = make_server('127.0.0.1', 0, web.app, threaded=True)
            print(f'HELP_TEST_URL=http://127.0.0.1:{server.server_port}', flush=True)
            server.serve_forever()
    else:
        unittest.main()

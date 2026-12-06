"""Verify cloud-init/Compose delivery of the connection API, including lab scope."""
from pathlib import Path
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[2] / 'GUACVM'


class InstallationTests(unittest.TestCase):
    def test_compose_scope_secret_and_delivery(self):
        source = (ROOT/'GUACVM_userdata.yaml').read_text(encoding='utf-8')
        cloud = yaml.safe_load(source.replace('__GUACVM_LAB_ID__','16'))
        compose = yaml.safe_load(next(f['content'] for f in cloud['write_files'] if f['path'].endswith('docker-compose.yml')))
        api = compose['services']['topology-api']
        self.assertEqual(api['environment']['GUACVM_LAB_ID'],'16')
        self.assertNotIn('ports',api)
        self.assertIn('./postgres-password:/run/secrets/postgres_password:ro',api['volumes'])
        self.assertEqual(next(f['permissions'] for f in cloud['write_files'] if f['path'].endswith('postgres-password')),'0600')
        for name in ['connections.py','nat_client.py','nat_manager.py','install_catalog.py','provisioning.py','connections.js','connections.css','capture_files.py','capture-files.js']:
            self.assertIn('wget -O /opt/guacamole/',source)
            self.assertIn('/'+name+' https://raw.githubusercontent.com/',source)
        self.assertIn('prepare_install.py',(ROOT/'GUACVM_installer.sh').read_text(encoding='utf-8'))
        self.assertEqual(api['environment']['GUACVM_SEED_MODE'],'empty')
        self.assertEqual(api['environment']['GUACVM_INSTALL_MANIFEST'],'/data/installation-manifest.json')
        self.assertNotIn('guacamole-db.sql.gz',source)
        self.assertNotIn('legacy-sessions.json',source)
        self.assertNotIn('/opt/guacamole/scripts/restore-guacamole-db.sh\n',source)
        self.assertIn('window.CYBERLAB_SESSIONS = [];',(ROOT/'nginx/web/sessions.js').read_text())
        for filename in ['nat.sh_bck','nginx/web/sessions.js_bck','scripts/nat_manager.py_bck']:
            self.assertTrue((ROOT/filename).is_file())
        self.assertIn('/run/cyberlab-nat:/run/cyberlab-nat:ro',api['volumes'])
        self.assertNotIn('/var/run/docker.sock',str(api))
        self.assertNotIn('privileged',api)
        self.assertTrue(any(f['path'].endswith('guac-nat-api.service') for f in cloud['write_files']))
        tmpfiles = next(f for f in cloud['write_files'] if f['path']=='/etc/tmpfiles.d/cyberlab-nat.conf')
        self.assertIn('f /run/xtables.lock 0600 root root -',tmpfiles['content'])
        unit = next(f['content'] for f in cloud['write_files'] if f['path'].endswith('guac-nat-api.service'))
        self.assertIn('After=guac-nat.service systemd-tmpfiles-setup.service',unit)
        self.assertIn('systemd-tmpfiles --create /etc/tmpfiles.d/cyberlab-nat.conf',cloud['runcmd'])

    def test_portal_reads_api_without_legacy_fallback(self):
        self.assertNotIn('src="/sessions.js"',(ROOT/'nginx/web/index.html').read_text())
        app = (ROOT/'nginx/web/app.js').read_text()
        self.assertIn("fetch('/api/sessions'",app)
        self.assertNotIn('window.CYBERLAB_SESSIONS',app)


if __name__ == '__main__':
    unittest.main(verbosity=2)

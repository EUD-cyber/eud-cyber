"""Verify fresh-install contents and bootstrap steps without a live VM."""
import ast
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[2]
PLATFORM = ROOT / 'TESTFILES/ATTACKER-V2'
sys.path.insert(0, str(PLATFORM / 'web'))
from reports import read_metadata
from scenario_model import catalogue
from retired_files import RETIRED_FILES


def installer():
    value = (ROOT / 'MRNOBODY/mrnobody_userdata.yaml').read_text(encoding='utf-8')
    config = yaml.safe_load(value)
    entry, = [item for item in config['write_files'] if item['path'] == '/usr/local/sbin/install-mrnobody']
    assert entry['owner'] == 'root:root' and entry['permissions'] == '0755'
    return value, entry['content']


class FreshInstall(unittest.TestCase):
    def test_updater_agent_lifecycle(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / 'tests/mrnobody/update_agent.py'), '-v'],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_outbound_agent_client(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "tests/mrnobody/agent_client.py"), "-v"],
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_master_registration_and_heartbeat(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "tests/mrnobody/master_registry.py"), "-v"],
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_single_vm_userdata_keeps_lab_template_and_installer_unchanged(self):
        sys.path.insert(0, str(ROOT))
        from MRNOBODY.single_vm_create import render_userdata
        original = (ROOT / "MRNOBODY/mrnobody_userdata.yaml").read_text(encoding="utf-8")
        before = yaml.safe_load(original)
        rendered = render_userdata(original, dict(vmid=9000, role="master", master_url=""),
                                   instance_id="a" * 16)
        after = yaml.safe_load(rendered)
        condition = ['test', '-f', '/opt/nordic-attack/state/bootstrap.ready']
        self.assertEqual(before["power_state"]["condition"], condition)
        self.assertEqual(after["power_state"]["condition"], condition)
        identity, = [entry for entry in after["write_files"] if entry["path"] == "/etc/mrnobody/single-vm.json"]
        self.assertEqual(json.loads(identity["content"]),
                         dict(vmid=9000, role="master", instance_id="a" * 16))
        self.assertEqual(identity["permissions"], "0600")
        for key in ("users", "packages", "runcmd"):
            self.assertEqual(before[key], after[key])
        installed = lambda config: next(entry["content"] for entry in config["write_files"]
                                        if entry["path"] == "/usr/local/sbin/install-mrnobody")
        self.assertEqual(installed(before), installed(after))

    def test_single_vm_first_boot(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "tests/mrnobody/single_vm_boot.py"), "-v"],
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_single_vm_creation(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "tests/mrnobody/single_vm_create.py"), "-v"],
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_single_vm_host_checks(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "tests/mrnobody/single_vm_host_checks.py"), "-v"],
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_single_vm_preview(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "tests/mrnobody/single_vm_preview.py"), "-v"],
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_installer_role_menu(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "tests/mrnobody/installer_roles.py"), "-v"],
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_deployment_configuration_and_health_status(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "tests/mrnobody/deployment_settings.py"), "-v"],
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_nginx_removes_beacons_and_preserves_gui_proxy(self):
        config = (PLATFORM / 'nginx/nordic-incident.conf').read_text()
        self.assertNotIn('mrnobody-beacon', config)
        self.assertIn('location / { return 301 https://$host$request_uri; }', config)
        self.assertRegex(config, r'location / \{\s+proxy_pass\s+http://127\.0\.0\.1:8082;')

    def test_installer_downloads_every_distributed_runtime_file(self):
        userdata, script = installer()
        pairs = re.findall(r'download_file\s*\\\s*\n\s*"([^"]+)"\s*\\\s*\n\s*"\$INSTALL_DIR/([^"]+)"', script)
        downloaded = dict(pairs)
        expected = {line.split('|', 1)[1] for line in (PLATFORM / 'update-manifest.txt').read_text().splitlines() if line and not line.startswith('#')}
        self.assertEqual(expected, set(downloaded))
        self.assertEqual(len(downloaded), len(pairs), 'Duplicate downloads')
        self.assertTrue(all(source == target for source, target in pairs))
        self.assertTrue(set(RETIRED_FILES).isdisjoint(downloaded))
        self.assertIn('main/INSTALLFILES/TESTFILES/ATTACKER-V2', script)
        self.assertIn('/usr/local/sbin/install-mrnobody', userdata)
        self.assertIn('-m compileall -q', script)

        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            base = Path(tmp)
            for source, target in pairs:
                destination = base / target
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(PLATFORM / source, destination)
            for path in (base / 'web').glob('*.py'):
                ast.parse(path.read_text(encoding='utf-8'), filename=path.name)
            caps = catalogue(base / 'scripts', read_metadata)
            self.assertTrue({f'{n:02}' for n in range(1, 12)} == set(caps))
            self.assertTrue((base / 'web/windows_actions.py').is_file())
            phases = read_metadata(base / 'scenarios/full-incident.sh')['SCENARIO_PHASES'].split(',')
            self.assertTrue(set(phases) <= set(caps))
            self.assertIn('09', phases)
            self.assertIn('10', phases)
            self.assertIn('11', phases)

            # Use only the files downloaded by cloud-init, without an updater
            # overlay. Import in a child so repository modules cannot mask gaps.
            # No scheduler thread, campaign, transport or service is started.
            smoke = '''
import app
import remote_actions
import p11_campaign
import reportlab
from pathlib import Path
import os
base = Path(os.environ['NORDIC_BASE_DIR'])
assert Path(app.__file__).parent == base / 'web'
assert Path(remote_actions.__file__).parent == base / 'web'
assert Path(p11_campaign.__file__).parent == base / 'web'
client = app.app.test_client()
for url in ('/', '/api/health', '/api/phases', '/api/planning/capabilities',
            '/api/custom-scenarios', '/api/schedules', '/api/reports',
            '/api/execution-status', '/static/app.js', '/static/planning.js',
            '/static/style.css'):
    response = client.get(url)
    assert response.status_code == 200, (url, response.status_code)
assert client.get('/api/health').get_json()['status'] == 'ok'
assert {f'{n:02}' for n in range(1, 12)} == set(app.planning.capabilities())
assert app.planning.store.path == base / 'data/planning/execution.sqlite3'
assert app.planning.store.path.is_file()
if os.name != 'nt':
    assert app.planning.store.directory.stat().st_mode & 0o777 == 0o700
    assert app.planning.store.path.stat().st_mode & 0o777 == 0o600
'''
            env = dict(os.environ, NORDIC_BASE_DIR=str(base),
                       PYTHONPATH=str(base / 'web') + os.pathsep + os.environ.get('PYTHONPATH', ''))
            result = subprocess.run([sys.executable, '-c', smoke], cwd=base / 'web',
                                    env=env, text=True, capture_output=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    @unittest.skipIf(os.name == 'nt', 'Embedded Bash syntax checked on Linux CI')
    def test_cloud_init_embedded_installer_bash_syntax(self):
        # bash -n parses only; it never executes filesystem/service/network actions.
        _, script = installer()
        result = subprocess.run(['bash', '-n'], input=script, text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipIf(os.name == 'nt', 'Embedded Bash behavior checked on Linux CI')
    def test_downloader_creates_the_docs_directory_before_first_write(self):
        _, script = installer()
        start = script.index('download_file() {')
        helper = script[start:script.index('\n}', start) + len('\n}')]
        stub = '''set -eu
BASE_URL=https://example.invalid
log() { :; }
fail() { exit 1; }
wget() {
    while [[ "$1" != -O ]]; do shift; done
    printf 'fixture' > "$2"
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'docs/fim-phases.md'
            result = subprocess.run(['bash', '-c', stub + helper + '\ndownload_file docs/fim-phases.md "$1"',
                                     'test-downloader', str(path)], text=True, capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(path.read_text(encoding='utf-8'), 'fixture')

    @unittest.skipIf(os.name == 'nt', 'Embedded shell behavior checked on Linux CI')
    def test_failed_install_keeps_the_poweroff_condition_false(self):
        config = yaml.safe_load(installer()[0])
        condition = config['power_state']['condition']
        command = next(step for step in config['runcmd'] if '/usr/local/sbin/install-mrnobody' in step)
        for install_status in (0, 1):
            with self.subTest(install_status=install_status), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)
                log = path / 'install.log'
                ready = path / 'bootstrap.ready'
                stub = path / 'fake-installer'
                stub.write_text(f'#!/bin/sh\nexit {install_status}\n', encoding='utf-8')
                stub.chmod(0o700)
                command_for_test = (command.replace('apt-get update', ':')
                                    .replace('/usr/local/sbin/install-mrnobody', str(stub))
                                    .replace('/var/log/mrnobody-install.log', str(log))
                                    .replace(condition[-1], str(ready)))
                result = subprocess.run(['sh', '-c', command_for_test], capture_output=True, timeout=10)
                self.assertEqual(result.returncode, install_status, result.stderr)
                self.assertEqual(ready.exists(), install_status == 0)
                self.assertEqual(log.exists(), install_status == 0)


if __name__ == '__main__':
    unittest.main()

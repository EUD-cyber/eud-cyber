"""Verify agent retirement with stubbed systemd and temporary unit files."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / 'TESTFILES/ATTACKER-V2'
UNITS = ('mrnobody-agent-jobs.service', 'mrnobody-agent.service')


class AgentRetirement(unittest.TestCase):
    def test_new_cloud_init_does_not_ship_or_enable_agent_units(self):
        userdata = (ROOT / 'MRNOBODY/mrnobody_userdata.yaml').read_text(encoding='utf-8')
        for unit in UNITS:
            self.assertNotIn(unit, userdata)
            self.assertFalse((PACKAGE / 'systemd' / unit).exists())
        self.assertIn('MRNOBODY_ROLE="standalone"', userdata)
        self.assertIn('nordic-incident-web.service', userdata)

    @unittest.skipUnless(shutil.which('bash'), 'Bash is required')
    def test_update_retires_only_old_agent_units_and_can_retry(self):
        updater = (PACKAGE / 'scripts/update.sh').read_text(encoding='utf-8')
        start = updater.index('retire_agent_units() {')
        end = updater.index('repair_nginx_config() {', start)
        helper = updater[start:end].replace('/etc/systemd/system', '$UNIT_DIR')
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            targets = base / 'units'
            sources = base / 'package/systemd'
            targets.mkdir()
            sources.mkdir(parents=True)
            for path in (targets, sources):
                for name in (*UNITS, 'nordic-incident-web.service'):
                    (path / name).write_text('unit')
            commands = '''
set -eu
UNIT_DIR="$1/units"
INSTALL_DIR="$1/package"
systemctl() { printf '%s\\n' "$*"; }
''' + helper + 'retire_agent_units\nretire_agent_units\n'
            result = subprocess.run(['bash', '-c', commands, 'agent-retirement', tmp],
                                    text=True, capture_output=True, check=True)
            self.assertEqual(result.stdout.splitlines(),
                             [*(f'disable --now {unit}' for unit in UNITS), 'daemon-reload'])
            for path in (targets, sources):
                self.assertEqual([item.name for item in path.iterdir()], ['nordic-incident-web.service'])


if __name__ == '__main__':
    unittest.main()

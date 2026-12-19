"""Check that standalone provisioning and updates omit the retired units."""
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / 'TESTFILES/ATTACKER-V2'


class StandaloneDistribution(unittest.TestCase):
    def test_cloud_init_and_update_install_only_the_local_web_service(self):
        userdata = (ROOT / 'MRNOBODY/mrnobody_userdata.yaml').read_text(encoding='utf-8')
        updater = (PACKAGE / 'scripts/update.sh').read_text(encoding='utf-8')
        for unit in ('mrnobody-agent-jobs.service', 'mrnobody-agent.service'):
            self.assertNotIn(unit, userdata)
            self.assertNotIn(unit, updater)
            self.assertFalse((PACKAGE / 'systemd' / unit).exists())
        self.assertIn('MRNOBODY_ROLE="standalone"', userdata)
        self.assertIn('nordic-incident-web.service', userdata)
        self.assertIn('nordic-incident-web.service', updater)


if __name__ == '__main__':
    unittest.main()

"""Exercise real local file changes and the independent Wazuh evidence contract."""

from datetime import datetime, timedelta
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest


INSTALLFILES = Path(__file__).resolve().parents[2]
SCRIPT = INSTALLFILES / 'TESTFILES/ATTACKER-V2/scripts/fim-phase.py'
spec = importlib.util.spec_from_file_location('fim_phase', SCRIPT)
fim = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fim)


def alert(action, agent='007'):
    syscheck = {key: value for key, value in action.items() if key != 'timestamp'}
    return {'timestamp': action['timestamp'], 'id': f'alert-{action["event"]}',
            'agent': {'id': agent}, 'syscheck': syscheck, 'rule': {'id': '550', 'level': 7}}


class FileIntegrityPhases(unittest.TestCase):
    def setUp(self):
        project = tempfile.TemporaryDirectory()
        self.addCleanup(project.cleanup)
        self.home = Path(project.name)
        self.lab = fim.Workspace(self.home)

    def test_content_changes_need_both_wazuh_alerts(self):
        prepared = self.lab.prepare('FIM-01')
        run_id = prepared['run_id']
        baseline = self.lab.path(run_id, 'modified').read_bytes()
        self.assertFalse(self.lab.path(run_id, 'added').exists())
        output = self.lab.run(run_id)
        self.assertNotEqual(baseline, self.lab.path(run_id, 'modified').read_bytes())
        self.assertEqual('T1565.001', output['mitre_attack'][0])
        records = [alert(action) for action in output['actions']]
        with tempfile.TemporaryDirectory() as output_dir:
            export = Path(output_dir) / 'alerts.ndjson'
            export.write_text('\n'.join(json.dumps(record) for record in records), encoding='utf-8')
            imported = fim.alerts(export)
        self.assertEqual('evidence_missing', fim.verify(output, '007', imported[:1])['status'])
        self.assertEqual('matched', fim.verify(output, '007', imported)['status'])
        self.assertEqual('evidence_missing', fim.verify(output, '008', imported)['status'])
        self.lab.cleanup(run_id)
        self.assertFalse(self.lab.path(run_id, 'modified').exists())
        self.assertFalse(self.lab.path(run_id, 'added').exists())
        self.assertEqual('completed', self.lab.load(run_id)['status'])

    def test_deletion_requires_correct_prior_hash_and_fresh_matching_alert(self):
        run_id = self.lab.prepare('FIM-02')['run_id']
        path = self.lab.path(run_id, 'deleted')
        baseline = path.read_bytes()
        outside = self.lab.files / 'keep.txt'
        outside.write_text('leave me alone', encoding='utf-8')
        result = self.lab.run(run_id)
        self.assertFalse(path.exists())
        action, = result['actions']
        self.assertEqual(fim.digest(baseline), action['sha256_before'])
        self.assertEqual(['T1070.004'], result['mitre_attack'])
        correct = alert(action)
        old = datetime.fromisoformat(action['timestamp']) - timedelta(days=1)
        wrong_hash = {**correct, 'syscheck': {**correct['syscheck'], 'sha256_before': '0' * 64}}
        self.assertEqual('evidence_missing', fim.verify(result, '007', [wrong_hash, {**correct, 'timestamp': old.isoformat()}])['status'])
        self.assertEqual('matched', fim.verify(result, '007', [{'_source': correct}])['status'])
        self.lab.cleanup(run_id)
        self.assertEqual('leave me alone', outside.read_text(encoding='utf-8'))
        with self.assertRaisesRegex(ValueError, 'prepared run'):
            self.lab.run(run_id)

    def test_refuses_link_or_modified_baseline(self):
        run_id = self.lab.prepare('FIM-02')['run_id']
        target = self.lab.path(run_id, 'deleted')
        target.write_text('user data', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'baseline changed'):
            self.lab.run(run_id)
        outside = self.home / 'outside.txt'
        target.replace(outside)
        os.link(outside, target)
        with self.assertRaisesRegex(ValueError, 'hard link'):
            self.lab.run(run_id)
        with self.assertRaisesRegex(ValueError, 'hard link'):
            self.lab.cleanup(run_id)
        self.assertEqual('user data', outside.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()

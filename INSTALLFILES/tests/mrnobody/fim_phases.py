"""Exercise real local file changes and the phase result contract."""

import importlib.util
import os
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest


INSTALLFILES = Path(__file__).resolve().parents[2]
SCRIPT = INSTALLFILES / 'TESTFILES/ATTACKER-V2/scripts/fim-phase.py'
spec = importlib.util.spec_from_file_location('fim_phase', SCRIPT)
fim = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fim)


class FileIntegrityPhases(unittest.TestCase):
    def setUp(self):
        project = tempfile.TemporaryDirectory()
        self.addCleanup(project.cleanup)
        self.home = Path(project.name)
        self.lab = fim.Workspace(self.home)

    def test_content_changes_record_both_local_file_operations(self):
        prepared = self.lab.prepare('FIM-01')
        run_id = prepared['run_id']
        baseline = self.lab.path(run_id, 'modified').read_bytes()
        self.assertFalse(self.lab.path(run_id, 'added').exists())
        output = self.lab.run(run_id)
        changed = self.lab.path(run_id, 'modified').read_bytes()
        self.assertNotEqual(baseline, changed)
        self.assertEqual('T1565.001', output['mitre_attack'][0])
        modified, added = output['actions']
        self.assertEqual(('modified', 'added'), (modified['event'], added['event']))
        self.assertEqual(fim.digest(baseline), modified['sha256_before'])
        self.assertEqual(fim.digest(changed), modified['sha256_after'])
        self.assertEqual(fim.digest(self.lab.path(run_id, 'added').read_bytes()), added['sha256_after'])
        self.assertEqual(output, self.lab.load(run_id))
        self.lab.cleanup(run_id)
        self.assertFalse(self.lab.path(run_id, 'modified').exists())
        self.assertFalse(self.lab.path(run_id, 'added').exists())
        self.assertEqual('completed', self.lab.load(run_id)['status'])

    def test_deletion_records_prior_hash_and_preserves_unrelated_files(self):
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
        self.assertEqual('deleted', action['event'])
        self.assertEqual(str(path), action['path'])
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

    def test_cli_changes_only_its_own_file_at_the_chosen_path(self):
        def cli(action, path):
            return subprocess.run([sys.executable, str(SCRIPT), '--workspace', str(self.home),
                                   'file', '--action', action, '--path', path],
                                  text=True, capture_output=True, timeout=15)

        relative = 'week 1\\file.txt'
        target = self.lab.files / 'week 1' / 'file.txt'
        created = json.loads(cli('create', relative).stdout)
        self.assertEqual(str(target), created['actions'][0]['path'])
        self.assertNotEqual(cli('create', relative).returncode, 0)
        modified = json.loads(cli('modify', relative).stdout)
        self.assertEqual(created['actions'][0]['sha256_after'], modified['actions'][0]['sha256_before'])
        deleted = json.loads(cli('delete', relative).stdout)
        self.assertEqual('deleted', deleted['actions'][0]['event'])
        self.assertFalse(target.exists())
        self.assertEqual('FIM-02', deleted['phase_id'])

        ordinary = self.lab.files / 'ordinary.txt'
        ordinary.write_text('leave me alone', encoding='utf-8')
        for action in ('modify', 'delete'):
            self.assertNotEqual(cli(action, 'ordinary.txt').returncode, 0)
        for path in ('../outside.txt', '/outside.txt', 'C:\\outside.txt', 'CON.txt', 'file.txt:ads'):
            self.assertNotEqual(cli('create', path).returncode, 0, path)
        self.assertEqual('leave me alone', ordinary.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()

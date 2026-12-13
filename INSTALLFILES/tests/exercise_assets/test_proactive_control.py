"""Behavioural checks for the student file-creation control, not classroom approval."""
import importlib.util
import os
from pathlib import Path
import stat
import tempfile
import unittest

SOURCE=Path(__file__).resolve().parents[2]/'TESTFILES/PROACTIVE-CONTROL/export_training.py'
spec=importlib.util.spec_from_file_location('export_training',SOURCE)
control=importlib.util.module_from_spec(spec)
spec.loader.exec_module(control)


@unittest.skipUnless(os.name=='posix','POSIX file modes require the Linux guest')
class ExportControlTests(unittest.TestCase):
    def test_creation_resists_permissive_umask_and_later_drift_is_detected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'synthetic.csv'
            previous=os.umask(0)
            try:control.create_export(path)
            finally:os.umask(previous)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode),0o600)
            self.assertTrue(control.check_export(path))
            path.chmod(0o644)
            self.assertFalse(control.check_export(path))

    def test_duplicate_and_symlink_paths_cannot_overwrite_existing_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            target=Path(directory)/'original.csv'
            target.write_text('original evidence')
            link=Path(directory)/'linked.csv'
            link.symlink_to(target)
            for path in (target,link):
                with self.assertRaises(FileExistsError):control.create_export(path)
            self.assertEqual(target.read_text(),'original evidence')
            self.assertFalse(control.check_export(link))


if __name__=='__main__':unittest.main(verbosity=2)

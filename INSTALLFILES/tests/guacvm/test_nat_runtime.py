"""Reproduce a missing ReadWritePaths file with real systemd, then repair it.

Run as root on a disposable systemd CI VM. Only a temporary fixture is changed;
the host's actual /run/xtables.lock and firewall are never modified.
"""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import yaml

ROOT=Path(__file__).resolve().parents[2]/'GUACVM'


class RuntimeTests(unittest.TestCase):
    def test_volatile_lock_recreated_before_sandbox_and_existing_inode_preserved(self):
        self.assertEqual(os.geteuid(),0,'Run with sudo on a disposable CI VM')
        cloud=yaml.safe_load((ROOT/'GUACVM_userdata.yaml').read_text())
        spec=next(f['content'] for f in cloud['write_files'] if f['path']=='/etc/tmpfiles.d/cyberlab-nat.conf')
        with tempfile.TemporaryDirectory(prefix='guac-nat-runtime-',dir='/run') as tmp:
            lock=Path(tmp)/'xtables.lock'
            conf=Path(tmp)/'tmpfiles.conf'
            conf.write_text(spec.replace('/run/xtables.lock',str(lock)))
            def probe(suffix):
                return subprocess.run(['systemd-run','--quiet','--wait','--collect','--pipe',
                    '--unit=guac-nat-fixture-'+str(os.getpid())+'-'+suffix,
                    '--property=ProtectSystem=strict','--property=ReadWritePaths='+str(lock),
                    '/usr/bin/test','-w',str(lock)],capture_output=True,text=True,timeout=20)
            failed=probe('missing')
            self.assertNotEqual(failed.returncode,0)
            self.assertIn('226',failed.stdout+failed.stderr)
            # Two cycles model a boot clearing the volatile lock, followed by
            # tmpfiles recreating it before the sandbox starts.
            for cycle in range(2):
                subprocess.run(['systemd-tmpfiles','--create',str(conf)],check=True,timeout=10)
                self.assertTrue(lock.is_file())
                self.assertEqual(lock.stat().st_mode & 0o777,0o600)
                started=probe('created-'+str(cycle))
                self.assertEqual(started.returncode,0,started.stdout+started.stderr)
                lock.write_text('existing-lock-sentinel')
                inode=lock.stat().st_ino
                subprocess.run(['systemd-tmpfiles','--create',str(conf)],check=True,timeout=10)
                self.assertEqual(lock.read_text(),'existing-lock-sentinel')
                self.assertEqual(lock.stat().st_ino,inode)
                lock.unlink()


if __name__=='__main__': unittest.main(verbosity=2)

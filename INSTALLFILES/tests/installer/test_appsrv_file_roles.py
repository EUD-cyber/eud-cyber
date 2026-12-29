"""Test cloud-init rendering and optional Linux file-role provisioning.

Only run the integration test in a disposable Linux container. It creates real
local users there. Normal test discovery runs the renderer test without root.
"""
import base64
import csv
import importlib.util
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


CLI = Path(__file__).resolve().parents[2] / "APPSRV01" / "cyberlab-files"
ROOT = Path("/srv/cyberlab")
REPORT = ROOT / "shift-reports" / "shift-report.csv"
COPIES = ROOT / "risk-management"
ROLES = ("operations", "employee")
DISPOSABLE = (sys.platform == "linux" and os.geteuid() == 0
              and os.environ.get("CYBERLAB_DISPOSABLE") == "1")


class RenderTest(unittest.TestCase):
    def test_installs_helper_without_activating_roles(self):
        import yaml
        spec = importlib.util.spec_from_file_location(
            "appsrv_userdata", CLI.with_name("prepare_userdata.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "cloud-init.yaml"
            with patch.object(module.ot_assets, "cloud_files",
                              return_value="  - path: /opt/example\n    content: sample\n") as assets:
                module.render(output)
            assets.assert_called_once_with("app")
            config = yaml.safe_load(output.read_text(encoding="utf-8"))
        files = {item["path"]: item for item in config["write_files"]}
        self.assertIn("/opt/example", files)
        helper = files["/usr/local/sbin/cyberlab-files"]
        self.assertEqual(helper["owner"], "root:root")
        self.assertEqual(helper["permissions"], "0755")
        self.assertEqual(helper["encoding"], "b64")
        self.assertEqual(base64.b64decode(helper["content"]), CLI.read_bytes())
        self.assertNotIn("cyberlab-files", str(config["runcmd"]))
        self.assertTrue(set(ROLES).isdisjoint(item["name"] for item in config["users"]))


@unittest.skipUnless(DISPOSABLE, "requires opt-in and a disposable Linux root filesystem")
class FileRoleTests(unittest.TestCase):
    def cli(self, *args, rejected=False):
        result = subprocess.run([sys.executable, str(CLI), *args],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, not rejected,
                         f"{args}: {result.stdout} {result.stderr}")

    def as_role(self, role, path, operation, denied=False):
        import pwd
        account = pwd.getpwnam(role)
        program = (
            "from pathlib import Path\nimport sys\np = Path(sys.argv[1])\n"
            f"try:\n    {operation}\nexcept PermissionError:\n    sys.exit(13)\n"
        )
        result = subprocess.run(
            [sys.executable, "-I", "-c", program, str(path)], cwd="/",
            user=account.pw_uid, group=account.pw_gid,
            extra_groups=os.getgrouplist(role, account.pw_gid), capture_output=True,
        )
        self.assertEqual(result.returncode, 13 if denied else 0,
                         f"{role} {operation} on {path}: {result.stderr!r}")
        return result.stdout

    def check_roles(self, path, employee_write=False):
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o660 if employee_write else 0o640)
        for role in ROLES:
            data = self.as_role(role, path, "sys.stdout.buffer.write(p.read_bytes())")
            self.assertEqual(data, path.read_bytes())
            self.as_role(role, path, "p.open('r+b').close()",
                         denied=role == "employee" and not employee_write)

    def test_setup_roles_and_repair(self):
        import pwd
        self.assertFalse(os.path.lexists(ROOT), "start with a clean /srv/cyberlab")
        for role in ROLES:
            with self.assertRaises(KeyError):
                pwd.getpwnam(role)
        subprocess.run([sys.executable, str(CLI)], capture_output=True)
        self.assertFalse(os.path.lexists(ROOT))
        ROOT.mkdir(parents=True)
        self.cli("init", rejected=True)
        for role in ROLES:
            with self.assertRaises(KeyError):
                pwd.getpwnam(role)
        ROOT.rmdir()

        subprocess.run(["/usr/sbin/useradd", "--system", "--no-create-home",
                        "--no-log-init", "employee"], check=True)
        old_employee = pwd.getpwnam("employee")
        self.cli("init", rejected=True)
        self.assertEqual(pwd.getpwnam("employee"), old_employee)
        with self.assertRaises(KeyError):
            pwd.getpwnam("operations")
        self.assertFalse(ROOT.exists())
        subprocess.run(["/usr/sbin/userdel", "employee"], check=True)

        self.cli("init")
        for name in ("shift-reports", "risk-management", "monitoring",
                     "backup", "recovery", "exercise-data"):
            self.assertTrue((ROOT / name).is_dir(), name)
        for role in ROLES:
            account = pwd.getpwnam(role)
            self.assertNotEqual(account.pw_uid, 0)
            self.assertIn(Path(account.pw_shell).name, ("nologin", "false"))
            self.assertTrue(any(line.startswith((role + ":!", role + ":*"))
                                for line in Path("/etc/shadow").read_text().splitlines()))
        self.assertEqual(REPORT.owner(), "operations")
        self.assertEqual(len(list(csv.reader(REPORT.read_text().splitlines()))), 3)
        self.check_roles(REPORT)
        data = REPORT.read_bytes()
        self.as_role("employee", REPORT, "p.open('wb').close()", denied=True)
        self.as_role("employee", REPORT, "p.unlink()", denied=True)
        self.assertEqual(REPORT.read_bytes(), data)

        for name in ("..", "../outside", "/tmp/outside", "x/y"):
            self.cli("copy", name, rejected=True)
        (COPIES / "linked").symlink_to(REPORT.parent, target_is_directory=True)
        self.cli("copy", "linked", rejected=True)
        first = COPIES / "learner1" / REPORT.name
        second = COPIES / "learner2" / REPORT.name
        for learner, copy in (("learner1", first), ("learner2", second)):
            self.cli("copy", learner)
            self.assertFalse(copy.samefile(REPORT))
            self.assertEqual(copy.read_bytes(), data)
            self.check_roles(copy, employee_write=True)
        self.as_role("employee", first, "p.write_bytes(b'changed by employee')")
        self.as_role("operations", first, "p.chmod(0o640)")
        self.check_roles(first)
        self.as_role("employee", first, "p.unlink()", denied=True)
        self.as_role("operations", REPORT, "p.write_bytes(b'updated by operations')")
        self.cli("init")
        self.cli("copy", "learner1")
        self.check_roles(first)
        self.assertEqual(first.read_bytes(), b"changed by employee")
        self.assertEqual(second.read_bytes(), data)
        self.assertEqual(REPORT.read_bytes(), b"updated by operations")


if __name__ == "__main__":
    unittest.main()

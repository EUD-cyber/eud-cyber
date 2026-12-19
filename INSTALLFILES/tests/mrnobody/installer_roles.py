"""Offline menu contracts for the shared installer."""
import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("installer_menu", ROOT / "installer_menu.py")
menu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(menu)
CURSES = types.SimpleNamespace(
    A_REVERSE=1, A_NORMAL=0, KEY_UP=1001, KEY_DOWN=1002,
    KEY_LEFT=1003, KEY_RIGHT=1004, KEY_ENTER=1005,
)


class Screen:
    def __init__(self, height=24, width=76):
        self.height, self.width, self.lines = height, width, {}
    def getmaxyx(self):
        return self.height, self.width
    def erase(self):
        self.lines = {}
    def addnstr(self, y, x, text, limit, attr):
        self.lines[y] = text[:limit]
    def refresh(self):
        pass


class MenuRoles(unittest.TestCase):
    def setUp(self):
        self.patch = patch.dict(sys.modules, {"curses": CURSES})
        self.patch.start()
        self.addCleanup(self.patch.stop)
        rows = [dict(tag=tag, name=name, base=base, cpu=2, memory_mib=2048, disk_gib=32)
                for tag, prefix, name, relative, base in menu.VMS]
        self.profiles = {profile: dict(profile=profile, rows=rows) for profile in ("Big", "Mini")}
        self.view = menu.Menu(self.profiles)

    def test_profile_keys_cycle_big_mini_single(self):
        for expected in ("Mini", "Single VM", "Big"):
            self.view.handle(CURSES.KEY_DOWN)
            self.assertEqual(self.view.profile, expected)
        before = self.view.profile
        self.view.handle(ord("m"))
        self.assertEqual(self.view.profile, before)

    def test_master_and_single_vm_cannot_be_selected(self):
        for profile in ("Single VM", "Single", "Master", "Custom"):
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                menu.validate_selection(dict(profile=profile, labs=1, components=["MRNOBODY"]))
        with self.assertRaises(ValueError):
            menu.validate_selection(dict(profile="Big", labs=1, components=["MASTER"]))

    def test_small_terminal_still_requests_resize(self):
        screen = Screen(23, 75)
        self.assertFalse(self.view.draw(screen))
        self.assertIn("mindst 76 kolonner og 24 linjer", screen.lines[0])


if __name__ == "__main__":
    unittest.main()

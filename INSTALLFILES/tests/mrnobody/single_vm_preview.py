"""Single VM planning contracts; never run Proxmox commands or create VMs."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from MRNOBODY import single_vm_plan as planner

spec = importlib.util.spec_from_file_location("single_preview_menu", ROOT / "installer_menu.py")
menu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(menu)


class SingleVMPreview(unittest.TestCase):
    def setUp(self):
        temporary_directory = tempfile.TemporaryDirectory
        def temporary(**options):
            options.setdefault("dir", ROOT)
            return temporary_directory(**options)
        patcher = patch("tempfile.TemporaryDirectory", side_effect=temporary)
        patcher.start()
        self.addCleanup(patcher.stop)

    def raw(self, **changes):
        value = dict(role="master", vmid=9000, name="mrnobody-master", bridge="vmbr7",
                     ipv4="192.0.2.10/24", gateway="192.0.2.1", dns="192.0.2.53",
                     cpu=4, memory_mib=4096, disk_expansion="32G",
                     disk_storage="local-lvm", snippet_storage="local")
        value.update(changes)
        return value

    def test_valid_master_plan_is_explicitly_inactive(self):
        plan = planner.validate_plan(self.raw())
        self.assertEqual(plan["kind"], "single-vm-preview")
        self.assertFalse(plan["deployment_enabled"])
        self.assertEqual(plan["role"], "master")
        self.assertEqual(plan["ipv4"], "192.0.2.10/24")
        self.assertEqual(plan["bridge"], "vmbr7")

    def test_proxmox_vmid_boundaries_and_point_to_point_subnet(self):
        for vmid in (100, 999_999_999):
            self.assertEqual(planner.validate_plan(self.raw(vmid=vmid))["vmid"], vmid)
        plan = planner.validate_plan(self.raw(ipv4="192.0.2.0/31", gateway="192.0.2.1"))
        self.assertEqual(plan["ipv4"], "192.0.2.0/31")

    def test_optional_gateway_and_agent_url(self):
        for role in ("standalone", "agent", "master"):
            plan = planner.validate_plan(self.raw(role=role, gateway=""))
            self.assertEqual(plan["gateway"], "")
        self.assertEqual(planner.validate_plan(self.raw(role="agent", master_url="https://master.example:8443/api"))["master_url"],
                         "https://master.example:8443/api")

    def test_invalid_identity_and_schema(self):
        for changes in (dict(role="slave"), dict(role="Master"), dict(vmid=True), dict(vmid=0),
                        dict(vmid="9000"), dict(vmid=99), dict(vmid=1_000_000_000), dict(name="-master"), dict(name="master;id"),
                        dict(name="x" * 64), dict(bridge="vmbr7;id"), dict(bridge="x" * 16),
                        dict(bridge="vmbr 7"), dict(name=None), dict(extra="unexpected")):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                planner.validate_plan(self.raw(**changes))
        with self.assertRaises(ValueError):
            planner.validate_plan({})
        with self.assertRaises(ValueError):
            planner.validate_plan([])

    def test_invalid_networks(self):
        for changes in (dict(ipv4="192.0.2.10"), dict(ipv4="192.0.2.0/24"),
                        dict(ipv4="192.0.2.255/24"), dict(ipv4="127.0.0.1/8"),
                        dict(ipv4="224.0.0.1/24"), dict(ipv4="0.0.0.0/24"),
                        dict(ipv4="2001:db8::1/64"), dict(ipv4="255.255.255.255/32"), dict(gateway="192.0.3.1"),
                        dict(gateway="192.0.2.10"), dict(gateway="192.0.2.0"),
                        dict(gateway="192.0.2.255"), dict(dns="not-an-ip"),
                        dict(dns="0.0.0.0"), dict(dns="224.0.0.1")):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                planner.validate_plan(self.raw(**changes))

    def test_master_url_is_only_an_optional_agent_input(self):
        for role, url in (("master", "https://master.example"), ("standalone", "https://master.example"),
                          ("agent", "http://master.example"), ("agent", "https://user:secret@master.example"),
                          ("agent", "https://master.example?token=secret"), ("agent", "https://master.example/#x"),
                          ("agent", "https://master.example:0"), ("agent", "https://master.example:65536"),
                          ("agent", "$(id)"), ("agent", None)):
            with self.subTest(role=role, url=url), self.assertRaises(ValueError):
                planner.validate_plan(self.raw(role=role, master_url=url))

    def test_prompt_shows_plan_without_commands_or_network(self):
        answers = iter(["", "9000", "", "192.0.2.10/24", "192.0.2.1", "192.0.2.53", "", "", "", "local-lvm", "local", ""])
        output = []
        with patch("subprocess.run", side_effect=AssertionError("unexpected command")), \
             patch("os.system", side_effect=AssertionError("unexpected shell")), \
             patch("socket.create_connection", side_effect=AssertionError("unexpected network")):
            plan = planner.interactive_preview("vmbr7", read=lambda prompt: next(answers), write=output.append, offline=True)
        self.assertEqual(plan["role"], "master")
        self.assertEqual(plan["bridge"], "vmbr7")
        self.assertFalse(plan["deployment_enabled"])
        self.assertEqual(plan["host_check"]["status"], "not_checked")
        self.assertIn("Ingen VM oprettes", "\n".join(output))
        self.assertIn("Ingen indstillinger er gemt", "\n".join(output))

    def test_other_roles_return_before_any_vm_or_network_questions(self):
        for role in ("agent", "standalone"):
            reader = Mock(side_effect=[role])
            plan = planner.interactive_preview("vmbr7", read=reader, write=lambda value: None, offline=True)
            self.assertIsNone(plan)
            self.assertEqual(reader.call_count, 1)

    def test_master_reuses_initial_bridge_and_prompts_for_ip(self):
        answers = iter(["master", "9000", "", "192.0.2.10/24", "192.0.2.1", "192.0.2.53",
                        "", "", "", "local-lvm", "local", ""])
        prompts = []
        def read(prompt):
            prompts.append(prompt)
            return next(answers)
        plan = planner.interactive_preview("vmbr7", read=read, write=lambda value: None, offline=True)
        self.assertEqual(plan["bridge"], "vmbr7")
        self.assertEqual(plan["ipv4"], "192.0.2.10/24")
        self.assertFalse(any(prompt.startswith("Bridge") for prompt in prompts))
        self.assertTrue(any(prompt.startswith("Master IPv4/CIDR") for prompt in prompts))

    def test_cancel_and_invalid_input_do_not_return_a_plan(self):
        for response in ("q", KeyboardInterrupt(), EOFError()):
            reader = Mock(side_effect=response) if isinstance(response, BaseException) else lambda prompt: response
            self.assertIsNone(planner.interactive_preview(read=reader, write=lambda value: None, offline=True))
        answers = iter(["master", "vmbr7", "invalid-vmid", "q"])
        messages = []
        self.assertIsNone(planner.interactive_preview(read=lambda prompt: next(answers), write=messages.append, offline=True))
        self.assertIn("Ugyldig plan", "\n".join(messages))

    def test_lab_http_is_supported_by_master_and_agent_but_not_standalone(self):
        self.assertEqual(planner.validate_plan(self.raw(role="agent", master_url="http://master.test", lab_http=True))["master_url"],
                         "http://master.test")
        self.assertTrue(planner.validate_plan(self.raw(role="master"))["lab_http"])
        for changes in (dict(role="standalone", lab_http=True),
                        dict(role="agent", lab_http="1"), dict(role="agent", master_url="http://master.test"),
                        dict(role="agent", lab_http=True, master_url="http://user:pass@master.test"),
                        dict(role="agent", lab_http=True, master_url="http://master.test:0")):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                planner.validate_plan(self.raw(**changes))

    def test_static_network_is_read_from_shared_installer_without_shell(self):
        source = (ROOT / "MRNOBODY/mrnobody_installer.sh").read_text(encoding="utf-8")
        source = source.replace("192.168.2.254/24", "192.168.2.253/24")
        with patch("subprocess.run", side_effect=AssertionError("Must only read assignments")):
            network = planner.lab_network_defaults(7, source=source)
        self.assertEqual(network["ipv4_2"], "192.168.2.253/24")
        self.assertEqual(network["bridge1"], "lab7_oobm")
        self.assertEqual(network["gateway"], "192.168.1.1")
        with self.assertRaisesRegex(ValueError, "Kun Slave"):
            planner.validate_plan(self.raw(lab=7))

if __name__ == "__main__":
    unittest.main()

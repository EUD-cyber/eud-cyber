"""Persist the measured GRO workaround on data interfaces, excluding OOBM."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'SONIC'))
import guest_config as guest


class GroTests(unittest.TestCase):
    def test_all_twenty_underlying_data_interfaces_are_changed_and_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for number in range(21): (root/f'eth{number}').mkdir()
            with patch.object(guest.subprocess,'run') as change, patch.object(guest.subprocess,'check_output',return_value='generic-receive-offload: off\n') as inspect:
                guest.disable_data_gro(root)
                # The last SONiC port is Ethernet76, but the Linux interface is eth20.
                self.assertEqual([call.args[0] for call in change.call_args_list],
                    [['ethtool','-K',f'eth{n}','gro','off'] for n in range(1,21)])
                self.assertEqual([call.args[0] for call in inspect.call_args_list],
                    [['ethtool','-k',f'eth{n}'] for n in range(1,21)])

    def test_missing_interfaces_stop_before_any_offload_changes(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(guest.time,'monotonic',side_effect=[0,61]), patch.object(guest.subprocess,'run') as change:
            with self.assertRaisesRegex(RuntimeError,'Data interfaces missing'):
                guest.disable_data_gro(Path(tmp))
            change.assert_not_called()

    def test_driver_error_or_gro_still_enabled_is_not_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for number in range(1,21): (root/f'eth{number}').mkdir()
            with patch.object(guest.subprocess,'run'), patch.object(guest.subprocess,'check_output',return_value='generic-receive-offload: on\n'):
                with self.assertRaisesRegex(RuntimeError,'GRO remains enabled on data interface eth1'):
                    guest.disable_data_gro(root)
            with patch.object(guest.subprocess,'run',side_effect=subprocess.CalledProcessError(1,['ethtool'])):
                with self.assertRaises(subprocess.CalledProcessError): guest.disable_data_gro(root)

    def test_service_reapplies_offloads_at_boot_without_reapplying_vlans(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(guest.subprocess,'run') as run:
            root=Path(tmp)
            guest.install_gro_service(root)
            first=(root/'cyberlab-sonic-gro.service').read_text()
            self.assertIn('WantedBy=multi-user.target',first)
            self.assertIn('ExecStart=/usr/bin/python3 /var/lib/cyberlab/guest-config.py --offloads-only',first)
            self.assertEqual([call.args[0] for call in run.call_args_list], [
                ['systemctl','daemon-reload'], ['systemctl','enable','cyberlab-sonic-gro.service'],
                ['systemctl','restart','cyberlab-sonic-gro.service'],
                ['systemctl','is-active','--quiet','cyberlab-sonic-gro.service']])
            guest.install_gro_service(root)
            self.assertEqual((root/'cyberlab-sonic-gro.service').read_text(),first)
            self.assertFalse((root/'cyberlab-sonic-gro.tmp').exists())


if __name__=='__main__':unittest.main()

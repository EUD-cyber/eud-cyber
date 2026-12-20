"""Offline prompt/worker tests; no real host commands, services or VMs."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("installer_menu", ROOT / "installer_menu.py")
menu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(menu)


class LabMenuTests(unittest.TestCase):
    def test_mrnobody_remains_optional_without_a_role_prompt(self):
        from test_installer_menu import FAKE_CURSES, Screen
        profiles = {p: menu.hardware(ROOT, p, {}) for p in ("Big", "Mini")}
        with patch.dict(sys.modules, {"curses": FAKE_CURSES}):
            for profile in profiles:
                for labs in range(1, 17):
                    for components in ([], ['MRNOBODY']):
                        view = menu.Menu(profiles)
                        view.profile, view.labs = profile, labs
                        view.stage, view.selected = "options", set(components)
                        screen = Screen([10], size=(24, 76))
                        self.assertEqual(view.run(screen), dict(profile=profile, labs=labs, components=components))
                        self.assertFalse(any('Master' in line for line in screen.frames[-1].values()))
        for role in ('master', 'agent'):
            with self.assertRaises(ValueError):
                menu.validate_selection(dict(profile='Big', labs=1, components=['MRNOBODY'], mrnobody_role=role))


@unittest.skipUnless(sys.platform == "linux" and shutil.which("bash") and os.geteuid() == 0,
                     "Requires Linux root; all host operations are stubbed")
class ForegroundAndWorkerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        (self.root / "snippets").mkdir()
        for name in ("deploy.sh", "installer_menu.py"):
            source = (ROOT / name).read_text()
            if name == "deploy.sh":
                # Stub host preparation together with all other host operations.
                start = source.index("prepare_host() (\n")
                end = source.index("\n)\n", start) + len("\n)\n")
                source = source[:start] + "prepare_host() { bash host-setup.sh; }\n" + source[end:]
            self.write(name, source)
        self.write("bin/pvesh", "#!/bin/bash\necho '[]'\n")
        self.write("bin/ovs-vsctl", '#!/bin/bash\nexit 2\n')
        self.write("bin/pvesm", '#!/bin/bash\nprintf "%s/snippets/mrnobody_userdata.yaml\\n" "$PWD"\n')
        self.write("bin/tmux", '''#!/bin/bash
if [[ "$1" == has-session ]]; then exit 1; fi
printf 'tmux\\n' >> events
shift 4
# Simulate stale server values before applying the explicitly passed environment.
export MRNOBODY_ROLE=master MRNOBODY_MASTER_URL=https://stale.test
exec "$@" </dev/null
''')
        for name in ("repo.sh", "host-setup.sh", "open-vswitch-pre.sh", "open-vswitch.sh", "open-vswitch-last.sh",
                     "OPNSENSE/generate_config.sh", "GUACVM/GUACVM_ip.sh", "OPNSENSE/OPNSENSE_installer.sh",
                     "GUACVM/GUACVM_installer.sh", "KALI01/KALI01_installer.sh", "VULNSRV01/VULNSRV01_installer.sh"):
            self.write(name, f'#!/bin/bash\nprintf "%s %s\\n" "{name}" "${{1:-}}" | tee -a events\n')
        # Execute actual validation/rendering; stop before VMID lookup and use
        # temporary snippets instead of the Proxmox directory.
        source = (ROOT / "MRNOBODY/mrnobody_installer.sh").read_text()
        prefix = source.split("# ===== Find next free VMID =====")[0]
        self.write("MRNOBODY/mrnobody_installer.sh", prefix)
        shutil.copyfile(ROOT / "MRNOBODY/mrnobody_userdata.yaml", self.root / "MRNOBODY/mrnobody_userdata.yaml")

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        path.chmod(0o755)

    def deploy(self, profile="Big", labs=1, role="agent", url="", answers="master.test:8080\n", selected=True):
        env = dict(os.environ, PATH=str(self.bin) + ":" + os.environ["PATH"],
                   MRNOBODY_ROLE=role, MRNOBODY_MASTER_URL=url)
        return subprocess.run(["bash", "deploy.sh", profile, str(labs), *(["MRNOBODY"] if selected else [])],
                              cwd=self.root, env=env, input=answers, text=True, capture_output=True, timeout=20)

    def test_mrnobody_puts_lan3_on_the_fourth_nic_without_another_default_gateway(self):
        installer = ROOT / 'MRNOBODY/mrnobody_installer.sh'
        self.write('MRNOBODY/mrnobody_installer.sh', installer.read_text().split('# ===== Start VM =====')[0])
        (self.root / 'SONIC').symlink_to(ROOT / 'SONIC', target_is_directory=True)
        (self.root / 'LOGS').mkdir()
        (self.root / 'noble-server-cloudimg-amd64.img').touch()
        self.write('bin/qm', '''#!/usr/bin/env python3
import json
import sys
with open('qm-arguments', 'a', encoding='utf-8') as calls:
    calls.write(json.dumps(sys.argv[1:]) + '\\n')
raise SystemExit(2 if sys.argv[1] == 'status' else 0)
''')
        for mode, lan3_bridge in (('ovs', None), ('ovs', 'lab1_lan3'), ('sonic', 'SW_LAN1_Eth76')):
            with self.subTest(mode=mode, bridge=lan3_bridge):
                trace = self.root / 'qm-arguments'
                trace.unlink(missing_ok=True)
                self.write('bin/ovs-vsctl', '#!/bin/bash\nexit ' + ('0' if lan3_bridge else '2') + '\n')
                env = dict(os.environ, PATH=str(self.bin) + ':' + os.environ['PATH'], CYBERLAB_NETWORK_MODE=mode)
                result = subprocess.run(['bash', 'MRNOBODY/mrnobody_installer.sh', '1'], cwd=self.root,
                                        env=env, capture_output=True, text=True, timeout=15)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                calls = [json.loads(line) for line in trace.read_text().splitlines()]
                create = next(args for args in calls if args[0] == 'create')
                network = next(args for args in calls if '--ipconfig0' in args)
                self.assertEqual(network[network.index('--ipconfig0') + 1], 'ip=192.168.1.254/24,gw=192.168.1.1')
                if lan3_bridge:
                    self.assertEqual(create[create.index('--net3') + 1], f'virtio,bridge={lan3_bridge}')
                    self.assertEqual(network[network.index('--ipconfig3') + 1], 'ip=192.168.3.254/24')
                else:
                    self.assertNotIn('--net3', create)
                    self.assertNotIn('--ipconfig3', network)

    def test_all_labs_get_standalone_snippets_with_closed_worker_stdin(self):
        for profile in ('Big', 'Mini'):
            for labs in range(1, 17):
                with self.subTest(profile=profile, labs=labs):
                    (self.root / 'events').unlink(missing_ok=True)
                    for path in (self.root / 'snippets').glob('*'):
                        path.unlink()
                    result = self.deploy(profile, labs, role='agent', url='https://stale.test', answers='')
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertNotIn('Indtast Master', result.stdout)
                    events = (self.root / 'events').read_text().splitlines()
                    expected = [f'{script} {lab}' for lab in range(1, labs + 1)
                                for script in ('OPNSENSE/generate_config.sh', 'GUACVM/GUACVM_ip.sh')]
                    self.assertEqual(events[:labs * 2], expected)
                    self.assertLess(events.index('repo.sh '), events.index('tmux'))
                    snippets = list((self.root / 'snippets').glob('*.yaml'))
                    self.assertEqual(len(snippets), labs)
                    template = (self.root / 'MRNOBODY/mrnobody_userdata.yaml').read_bytes()
                    for snippet in snippets:
                        self.assertEqual(snippet.read_bytes(), template)

    def test_sonic_switches_run_only_inside_closed_input_worker_before_endpoints(self):
        # Host preparation is stubbed; execute the actual deploy.sh worker builder.
        self.write('SONIC/big_network.py', '''import sys
if sys.argv[1] == 'prepare':
    with open('events','a') as f: f.write('sonic-cables\\n')
    print('1901,2901')
''')
        for name in ('network.sh','install.py','serial_bootstrap.py','guest_config.py','port-plan.json','progress.py','switch_ports.py','cleanup.py'):
            self.write('SONIC/'+name,'# fixture dependency\n')
        self.write('SONIC/SONIC_installer.sh', '''#!/bin/bash
set -e
if read -r value; then echo 'Worker input should be closed' >&2; exit 99; fi
[[ "$CYBERLAB_NETWORK_MODE" == sonic && "$SONIC_CPU" == 4 ]]
printf 'SONIC %s %s\\n' "$1" "$2" >> events
printf 'manifest %s\\n' "$GUACVM_COMPONENTS" >> events
printf 'switch-selection %s\\n' "$3" >> events
''')
        self.write('bin/tmux', '''#!/bin/bash
if [[ "$1" == has-session ]]; then exit 1; fi
printf 'tmux\\n' >> events
shift 4
export CYBERLAB_NETWORK_MODE=ovs SONIC_CPU=999
exec "$@" </dev/null
''')
        env=dict(os.environ,PATH=str(self.bin)+':'+os.environ['PATH'],CYBERLAB_NETWORK_MODE='sonic',SONIC_CPU='3')
        result=subprocess.run(['bash','deploy.sh','Big','2'],cwd=self.root,env=env,input='',text=True,capture_output=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        events=(self.root/'events').read_text().splitlines()
        self.assertLess(events.index('sonic-cables'),events.index('OPNSENSE/OPNSENSE_installer.sh 1'))
        tmux_index=events.index('tmux')
        for lab in (1,2):
            switch_indices=[events.index(f'SONIC {lab} 1')]
            self.assertNotIn(f'SONIC {lab} 2', events)
            self.assertNotIn(f'SONIC {lab} 3', events)
            self.assertTrue(all(index>tmux_index for index in switch_indices))
            self.assertEqual(switch_indices,sorted(switch_indices))
            self.assertLess(switch_indices[-1],events.index(f'GUACVM/GUACVM_installer.sh {lab}'))
        self.assertEqual(events.count('manifest OPNSENSE,GUACVM,KALI01,VULNSRV01,SONIC'),2)
        self.assertEqual(events.count('switch-selection OPNSENSE,GUACVM,KALI01,VULNSRV01,SONIC'),2)
        self.write('WAZUH/WAZUH_installer.sh','#!/bin/bash\ntrue\n')
        result=subprocess.run(['bash','deploy.sh','Big','1','WAZUH'],cwd=self.root,env=env,input='',text=True,capture_output=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn('switch-selection OPNSENSE,GUACVM,KALI01,VULNSRV01,SONIC,WAZUH',
                      (self.root/'events').read_text().splitlines())
        (self.root/'events').unlink()
        result=subprocess.run(['bash','deploy.sh','Mini','1'],cwd=self.root,env=env,input='',text=True,capture_output=True,timeout=20)
        self.assertNotEqual(result.returncode,0)
        self.assertFalse((self.root/'events').exists())

    def test_wazuh_worker_runs_once_per_lab(self):
        self.write("WAZUH/WAZUH_installer.sh",
                   '#!/bin/bash\nprintf "WAZUH %s\\n" "$1" >> events\n')
        env = dict(os.environ, PATH=str(self.bin) + ":" + os.environ["PATH"])
        for profile, labs in (("Big", 1), ("Mini", 2), ("Big", 16)):
            with self.subTest(profile=profile, labs=labs):
                (self.root / "events").unlink(missing_ok=True)
                result = subprocess.run(
                    ["bash", "deploy.sh", profile, str(labs), "WAZUH", "WAZUH"],
                    cwd=self.root, env=env, input="", text=True, capture_output=True, timeout=20,
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                events = (self.root / "events").read_text().splitlines()
                self.assertEqual([event for event in events if event.startswith("WAZUH ")],
                                 [f"WAZUH {lab}" for lab in range(1, labs + 1)])

    def test_guacvm_worker_receives_exact_base_and_optional_selection(self):
        self.write('GUACVM/GUACVM_installer.sh',
                   '#!/bin/bash\nprintf "%s" "$GUACVM_COMPONENTS" > guac-components\n')
        self.write('WAZUH/WAZUH_installer.sh','#!/bin/bash\ntrue\n')
        env=dict(os.environ,PATH=str(self.bin)+':'+os.environ['PATH'],GUACVM_COMPONENTS='KALI02,TPOT')
        result=subprocess.run(['bash','deploy.sh','Mini','1','WAZUH'],cwd=self.root,env=env,
                              text=True,capture_output=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertEqual((self.root/'guac-components').read_text(),'OPNSENSE,GUACVM,KALI01,VULNSRV01,WAZUH')

    @unittest.skipUnless(shutil.which("tmux"), "tmux is not installed")
    def test_real_tmux_server_overrides_stale_settings(self):
        tmux = shutil.which("tmux")
        socket = "mrnobody-test-" + self.root.name
        command = [tmux, "-L", socket, "-f", "/dev/null"]
        self.addCleanup(lambda: subprocess.run(command + ["kill-server"], capture_output=True))
        env = dict(os.environ, MRNOBODY_ROLE="master", MRNOBODY_MASTER_URL="https://stale.test")
        subprocess.run(command + ["new-session", "-d", "-s", "stale", "sleep 30"], env=env, check=True)
        self.write("bin/tmux", f'#!/bin/bash\nexec {tmux} -L {socket} -f /dev/null "$@"\n')
        target = self.root / "MRNOBODY/mrnobody_installer.sh"
        target.write_text('exec </dev/null\n' + target.read_text() +
                          'printf "%s\\n" "$MRNOBODY_ROLE" "$MRNOBODY_MASTER_URL" > worker-settings\n')
        result = self.deploy(role='agent', answers='')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        settings = self.root / 'worker-settings'
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and not settings.exists():
            time.sleep(0.05)
        self.assertTrue(settings.exists(), (self.root / 'deploy.log').read_text())
        self.assertEqual(settings.read_text(), 'standalone\n\n')
        rendered = next((self.root / 'snippets').glob('*')).read_text()
        self.assertIn('MRNOBODY_ROLE="standalone"\n', rendered)
        self.assertNotIn('https://stale.test', rendered)

    def test_install_shell_reads_profile_count_and_component_selection(self):
        source = (ROOT.parent / "install.sh").read_text()
        function = source[source.index("select_deployment() {"):].split("\n}\n", 1)[0] + "\n}\n"
        harness = '''set -euo pipefail
INSTALL_DIR="$PWD"
require_file() { test -s "$1"; }
configure_vm_resources() { :; }
die() { echo "$*" >&2; exit 1; }
python3() {
    case "$2" in
        resources) echo '{}' ;;
        choose) cp choice.json "${@: -1}" ;;
        *) command python3 "$@" ;;
    esac
}
''' + function + '''
export MRNOBODY_ROLE=master MRNOBODY_MASTER_URL=https://stale.test
select_deployment
printf '%s\\n' "$SPEC" "$LABCOUNT" "${OPTIONAL_COMPONENTS[@]}"
'''
        (self.root / 'choice.json').write_text(json.dumps(dict(profile='Mini', labs=16, components=['WAZUH', 'MRNOBODY'])))
        result = subprocess.run(['bash', '-c', harness], cwd=self.root, text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), ['Mini', '16', 'WAZUH', 'MRNOBODY'])


if __name__ == "__main__":
    unittest.main()

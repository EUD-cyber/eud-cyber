"""Real systemd/NAT sandbox regression; Docker is a bounded fixture, not a GUI test."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import uuid
import yaml

ROOT=Path(__file__).resolve().parents[2]/'GUACVM'


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


class RestartSandboxTests(unittest.TestCase):
    def test_fixed_service_can_restart_from_the_actual_read_only_nat_sandbox(self):
        self.assertEqual(os.geteuid(),0,'Run on a disposable systemd CI VM with sudo')
        runtime=load('capture_restart_runtime',ROOT/'capture/runtime.py')
        cloud=yaml.safe_load((ROOT/'GUACVM_userdata.yaml').read_text())
        unit=next(f['content'] for f in cloud['write_files'] if f['path']=='/etc/systemd/system/guac-nat-api.service')
        properties=[line for line in unit.splitlines() if line.startswith(
            ('NoNewPrivileges=','ProtectHome=','ProtectSystem=','RestrictAddressFamilies='))]
        self.assertIn('ProtectSystem=strict',properties)
        token=uuid.uuid4().hex[:12]
        target='cyberlab-capture-fixture-'+token+'.service'
        unit_path=Path('/run/systemd/system')/target
        with tempfile.TemporaryDirectory(prefix='capture-restart-',dir='/run') as directory:
            root=Path(directory);allowed=root/'allowed';allowed.mkdir()
            # ProtectHome hides the runner checkout under /home. Production
            # helpers live in /opt; stage identical bytes in readable /run.
            runtime_source=root/'runtime.py'
            runtime_source.write_bytes((ROOT/'capture/runtime.py').read_bytes())
            broker_source=root/'control.py'
            broker_source.write_bytes((ROOT/'capture/control.py').read_bytes())
            config=root/'config.json';config.write_text(json.dumps(dict(version=1,lab=1,
                capture_mac='02:00:00:00:00:01',protected_macs=['02:00:00:00:00:02','02:00:00:00:00:03'])))
            marker=root/'restarted.json';lock=root/'capture.lock'
            wrapper=root/'restart.py'
            wrapper.write_text('''import importlib.util,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('runtime',sys.argv[1])
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
r.CONFIG=Path(sys.argv[2]);r.LOCK=Path(sys.argv[3]);marker=Path(sys.argv[4])
def run(*args,**kwargs):
    assert args==('docker','restart','--time','5',r.CONTAINER),args
    marker.write_text(json.dumps(args))
r.run=run
r.container=lambda: {'owned_fixture':True}
r.attach=lambda config: True
sys.argv=['runtime','restart-viewer']
r.main()
''')
            command=[sys.executable,str(wrapper),str(runtime_source),str(config),str(lock),str(marker)]
            # Use production unit settings with only its executable/config path
            # replaced by a disposable fixture. No real container is restarted.
            import shlex
            service=runtime.restart_service().replace(
                'ExecStart=/usr/bin/python3 /opt/cyberlab-capture/runtime.py restart-viewer',
                'ExecStart='+shlex.join(command)).replace(
                'ConditionPathExists=/etc/cyberlab-capture.json','ConditionPathExists='+str(config))
            broker=root/'broker.py'
            broker.write_text('''import importlib.util,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('broker',sys.argv[1])
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
b.CONFIG=Path(sys.argv[2]);b.RESTART_UNIT=sys.argv[3]
print(json.dumps(b.request('restart-viewer',{})))
''')
            def sandbox(suffix,argv):
                args=['systemd-run','--wait','--collect','--pipe','--unit=capture-caller-'+token+'-'+suffix]
                for prop in properties: args.append('--property='+prop)
                args.append('--property=ReadWritePaths='+str(allowed))
                return subprocess.run(args+argv,capture_output=True,text=True,timeout=60)
            try:
                failed=sandbox('old',command)
                self.assertNotEqual(failed.returncode,0)
                self.assertIn('Read-only file system',failed.stdout+failed.stderr)
                self.assertFalse(marker.exists())
                unit_path.write_text(service)
                subprocess.run(['systemctl','daemon-reload'],check=True,timeout=20)
                fixed=sandbox('fixed',[sys.executable,str(broker),str(broker_source),str(config),target])
                self.assertEqual(fixed.returncode,0,fixed.stdout+fixed.stderr)
                self.assertIn('"restarted": true',fixed.stdout)
                self.assertTrue(lock.is_file())
                self.assertEqual(json.loads(marker.read_text()),['docker','restart','--time','5',runtime.CONTAINER])
            finally:
                subprocess.run(['systemctl','stop',target],capture_output=True,timeout=15)
                subprocess.run(['systemctl','reset-failed',target],capture_output=True,timeout=15)
                unit_path.unlink(missing_ok=True)
                subprocess.run(['systemctl','daemon-reload'],check=True,timeout=20)


if __name__=='__main__':unittest.main(verbosity=2)

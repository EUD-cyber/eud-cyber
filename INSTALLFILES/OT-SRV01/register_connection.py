"""Append the OT profile to an existing same-lab GuacVM manifest via QGA."""
import json
from pathlib import Path
import subprocess
import sys


def add_profile(path, lab, profile):
    import os
    import tempfile
    path = Path(path)
    current = path.read_text(encoding='utf-8')
    plan = json.loads(current)
    if plan.get('version') != 1 or plan.get('lab') != lab:
        raise ValueError('GuacVM manifest belongs to a different lab or version')
    if not isinstance(plan.get('components'), list) or not isinstance(plan.get('profiles'), list):
        raise ValueError('Invalid GuacVM manifest')
    if profile['component'] in plan['components']:
        return False  # Existing installer/manual ownership is left unchanged.
    plan['components'].append(profile['component'])
    plan['profiles'].append(profile)
    fd, temporary = tempfile.mkstemp(prefix='.ot-profile-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(plan, stream); stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
        if path.read_text(encoding='utf-8') != current:
            raise ValueError('GuacVM manifest changed during registration')
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary): os.unlink(temporary)
    return True


def register(lab, run=subprocess.run):
    if type(lab) is not int or not 1 <= lab <= 16: raise ValueError('Lab must be 1..16')
    profile = json.loads(Path(__file__).with_name('connections.json').read_text(encoding='utf-8'))
    guests = json.loads(run(['pvesh', 'get', '/cluster/resources', '--type', 'vm', '--output-format', 'json'],
                            check=True, capture_output=True, text=True, timeout=15).stdout)
    guacs = [g for g in guests if str(g.get('name', '')).lower() == f'lab{lab}-guacvm']
    if not guacs:
        print('No GuacVM in this lab; its next fresh installation will discover OT-SRV01.')
        return
    if len(guacs) != 1: raise ValueError('More than one GuacVM matches this lab')
    # Execute only our fixed helper inside the local VM, never credentials over SSH.
    import inspect
    code = 'from pathlib import Path\nimport json\nimport sys\n' + inspect.getsource(add_profile)
    code += '\npayload=json.load(sys.stdin)\nadd_profile("/opt/guacamole/data/installation-manifest.json", payload["lab"], payload["profile"])\n'
    result = run(['qm', 'guest', 'exec', str(guacs[0]['vmid']), '--pass-stdin', '1', '--', '/usr/bin/python3', '-c', code],
                 input=json.dumps(dict(lab=lab, profile=profile)), check=True, capture_output=True, text=True, timeout=60)
    response = json.loads(result.stdout)
    if not response.get('exited') or response.get('exitcode') != 0:
        raise ValueError('GuacVM profile registration failed; check guest-agent and installation manifest')
    print('OT-SRV01 SSH profile registered; the portal reconciles it automatically.')


if __name__ == '__main__':
    try: register(int(sys.argv[1]))
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print(str(error), file=sys.stderr); sys.exit(1)

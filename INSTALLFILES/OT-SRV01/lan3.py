"""Create only an isolated, unaddressed LAN3 (or requested LAN4) OVS bridge."""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import re
import subprocess
import tempfile


def prepare(lab, *, network=3, apply=False, interfaces=Path('/etc/network/interfaces'), run=subprocess.run):
    if type(lab) is not int or not 1 <= lab <= 16:
        raise ValueError('Lab must be 1..16')
    if interfaces.with_name('interfaces.new').exists():
        raise ValueError('Apply/revert pending Proxmox network changes first')
    if network not in (3, 4):
        raise ValueError('Only isolated LAN3/LAN4 bridges are supported')
    name = f'lab{lab}_lan{network}'
    original = interfaces.read_text()
    stanza = f'auto {name}\niface {name} inet manual\n    ovs_type OVSBridge\n'
    # Refuse foreign definitions rather than silently changing a host interface.
    sources = [interfaces] + list(interfaces.with_name('interfaces.d').glob('*'))
    definitions = []
    for path in sources:
        if not path.is_file(): continue
        content = path.read_text()
        for match in re.finditer(r'^iface\s+' + re.escape(name) + r'\s+.*(?:\n[ \t]+.*)*', content, re.M):
            definitions.append(match.group().strip())
    expected = f'iface {name} inet manual\n    ovs_type OVSBridge'
    if len(definitions) > 1 or (definitions and definitions[0] != expected):
        raise ValueError(f'LAN{network} has a nonstandard/duplicate definition; review it first')
    existing = run(['ip', '-j', 'link', 'show', 'dev', name], capture_output=True, text=True, check=False)
    ovs = run(['ovs-vsctl', 'br-exists', name], capture_output=True, text=True, check=False)
    if ovs.returncode not in (0, 2):
        raise ValueError('Cannot inspect Open vSwitch')
    if existing.returncode == 0 and ovs.returncode != 0:
        raise ValueError(f'LAN{network} name belongs to a non-OVS host interface')
    if ovs.returncode == 0 and not definitions:
        raise ValueError(f'An unowned runtime LAN{network} bridge already exists; review it first')
    if not apply: return name
    if not definitions:
        if interfaces.read_text() != original:
            raise ValueError('Host network configuration changed during preparation')
        backup = interfaces.with_name(f'interfaces.lan{network}-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
        backup.write_text(original)
        fd, temporary = tempfile.mkstemp(prefix=f'.lab-lan{network}-', dir=interfaces.parent)
        try:
            with os.fdopen(fd, 'w') as stream:
                stream.write(original.rstrip() + f'\n\n# CyberLab LAN{network}\n' + stanza)
            os.chmod(temporary, interfaces.stat().st_mode & 0o777)
            os.replace(temporary, interfaces)
        finally:
            if os.path.exists(temporary): os.unlink(temporary)
    if ovs.returncode == 2:
        run(['ovs-vsctl', 'add-br', name], check=True)
    run(['ip', 'link', 'set', 'dev', name, 'up'], check=True)
    return name


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--lab', type=int, required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    try:
        print(prepare(args.lab, apply=args.apply))
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f'LAN3 preparation stopped: {error}\n')

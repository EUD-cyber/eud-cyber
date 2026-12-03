#!/usr/bin/env python3
"""Remove only the installer-owned LAN1 switch VM 1901 and its empty OVS cables."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import uuid

import switch_ports as ports


def remove_stanzas(text, names):
    result = []
    owned = False
    for line in text.splitlines(keepends=True):
        fields = line.split('#', 1)[0].split()
        if fields and fields[0] == 'auto':
            remaining = [name for name in fields[1:] if name not in names]
            if len(remaining) != len(fields[1:]):
                comment = '#' + line.split('#', 1)[1].rstrip('\r\n') if '#' in line else ''
                if remaining:
                    result.append('auto ' + ' '.join(remaining) + (' ' + comment if comment else '') + '\n')
                elif comment:
                    result.append(comment + '\n')
                owned = False
                continue
        if re.match(r'^(?:iface|auto|allow-\S+|source|source-directory|mapping)\s', line):
            owned = len(fields) > 1 and fields[0] == 'iface' and fields[1] in names
            if owned:
                continue
        if owned and fields:
            # plan() validated this as the only option in an owned stanza.
            if fields != ['ovs_type', 'OVSBridge']:
                raise ports.PortError('Unexpected option in cable interface')
            continue
        result.append(line)
    return ''.join(result)


def plan():
    state_file = ports.STATE / 'SW_LAN1.json'
    state = json.loads(state_file.read_text())
    if state.get('name') != 'SW_LAN1' or state.get('switch_vmid') != 1901 or state.get('port_naming') != 'sonic' or state.get('legacy_port_naming'):
        raise ports.PortError('No matching installer ownership for VM 1901 / SW_LAN1')
    rows = ports.wiring('SW_LAN1', state['ports'])
    names = {row[1] for row in rows}
    if ports.INTERFACES.with_name('interfaces.new').exists():
        raise ports.PortError('Apply/revert pending Proxmox network changes first')
    network = ports.INTERFACES.read_text()
    ports.visible_network(network, rows, owned=True)  # Reject host IPs/foreign options.
    for file in ports.SNIPPETS.glob('*'):
        if file.is_file() and any(re.search(r'(?<![A-Za-z0-9_])' + re.escape(name) + r'(?![A-Za-z0-9_])', file.read_text()) for name in names):
            raise ports.PortError('Review cable references in ' + str(file))
    for file in ports.VM_CONFIGS.glob('*.conf'):
        if file.stem == '1901':
            continue
        # Include snapshot sections: restoring another VM must not lose its cable.
        for line in file.read_text().splitlines():
            if re.match(r'net\d+: ', line) and ports.bridge_of(line.split(': ', 1)[1]) in names:
                raise ports.PortError(f'{file.name} still uses a switch cable. Move that VM NIC before cleanup.')
    config = None
    if (ports.VM_CONFIGS / '1901.conf').exists():
        config = ports.command('qm', 'config', '1901').stdout
        parsed = ports.parse_config(config)
        if parsed.get('name') != 'lab1-sonicsw01' or ports.bridge_of(parsed.get('net0', '')) != 'lab1_oobm':
            raise ports.PortError('VM 1901 does not match the installed switch')
        for key, value in parsed.items():
            if re.fullmatch(r'(?:virtio|scsi|ide|sata|unused)\d+', key):
                if not re.fullmatch(r'[A-Za-z0-9_-]+:(?:[^,]*/)?vm-1901-[^,]+(?:,.*)?', value):
                    raise ports.PortError('Unexpected disk reference on VM 1901: ' + key)
    else:
        guests = json.loads(ports.command('pvesh', 'get', '/cluster/resources', '--type', 'vm', '--output-format', 'json').stdout)
        if any(int(g['vmid']) == 1901 for g in guests):
            raise ports.PortError('VM 1901 exists on another node; cleanup must run on its owner')
    for name in names:
        if ports.inspect_bridge(name, 1901):
            live = ports.command('ovs-vsctl', 'list-ports', name).stdout.splitlines()
            if any(not re.fullmatch(r'(?:tap1901i\d+|fwpr1901p\d+)', item) for item in live):
                raise ports.PortError('Another live interface uses ' + name)
    return dict(names=names, network=network, cleaned=remove_stanzas(network, names),
                config=config, state_file=state_file, state_text=state_file.read_text())


def apply(work):
    # All preflight checks finish before stopping or destroying any VM.
    backup = ports.STATE / 'backups' / ('cleanup-SW_LAN1-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:8])
    ports.atomic_write(backup / 'interfaces', work['network'])
    ports.atomic_write(backup / 'SW_LAN1.json', work['state_text'])
    if work['config'] is not None:
        ports.atomic_write(backup / '1901.conf', work['config'])
    print('Configuration backup (not a VM disk backup):', backup, flush=True)
    if work['config'] is not None:
        if 'status: running' in ports.command('qm', 'status', '1901').stdout:
            ports.command('qm', 'shutdown', '1901', '--timeout', '60')
        if 'status: stopped' not in ports.command('qm', 'status', '1901').stdout:
            raise ports.PortError('VM did not stop; nothing destroyed')
        fresh = plan()
        if fresh != work:
            raise ports.PortError('Configuration changed during shutdown; review and retry')
        ports.command('qm', 'destroy', '1901', '--purge', '1')
    else:
        if plan() != work:
            raise ports.PortError('Configuration changed; review and retry')
    remaining = plan()
    if remaining['config'] is not None or remaining['network'] != work['network']:
        raise ports.PortError('VM or network configuration changed; review and retry')
    for name in sorted(work['names']):
        if ports.inspect_bridge(name, 1901):
            if ports.command('ovs-vsctl', 'list-ports', name).stdout.strip():
                raise ports.PortError('Cable still has live ports: ' + name)
            ports.command('ovs-vsctl', '--if-exists', 'del-br', name)
    if ports.INTERFACES.read_text() != work['network'] or ports.INTERFACES.with_name('interfaces.new').exists():
        raise ports.PortError('Proxmox network config changed; retained ownership state for retry')
    ports.atomic_write(ports.INTERFACES, work['cleaned'], mode=ports.INTERFACES.stat().st_mode & 0o777)
    work['state_file'].unlink()
    print('Removed VM 1901 and its owned OVS cables. OOBM, other lab bridges, image cache and backups retained.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true', help='Permanently delete VM 1901 and its disks, then remove its owned cables')
    args = parser.parse_args()
    try:
        if not hasattr(os, 'geteuid') or os.geteuid() != 0:
            raise ports.PortError('Run as root on the Proxmox node hosting VM 1901')
        import fcntl
        with open('/run/lock/cyberlab-sonic-install.lock', 'a') as install_lock, open('/run/lock/cyberlab-switch-ports.lock', 'a') as ports_lock:
            fcntl.flock(install_lock, fcntl.LOCK_EX)
            fcntl.flock(ports_lock, fcntl.LOCK_EX)
            work = plan()
            print(('APPLY' if args.apply else 'DRY RUN') + ': delete VM 1901 / disks and these owned cables: ' + ', '.join(sorted(work['names'])))
            if args.apply:
                apply(work)
    except (ports.PortError, OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print('Switch cleanup stopped: ' + str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())

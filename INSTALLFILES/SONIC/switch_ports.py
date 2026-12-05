#!/usr/bin/env python3
"""Create persistent OVS cables for a SONiC VM. Default: read-only plan."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import uuid
from datetime import datetime, timezone

INTERFACES = Path('/etc/network/interfaces')
SNIPPETS = Path('/etc/network/interfaces.d')
VM_CONFIGS = Path('/etc/pve/qemu-server')
STATE = Path('/var/lib/cyberlab-switches')


class PortError(Exception):
    pass


def command(*args, check=True):
    return subprocess.run(args, check=check, capture_output=True, text=True)


def parse_config(text):
    result = {}
    for line in text.splitlines():
        if line.startswith('['):
            break
        if ': ' in line:
            key, value = line.split(': ', 1)
            result[key] = value
    return result


def bridge_of(nic):
    return next((part[7:] for part in nic.split(',') if part.startswith('bridge=')), '')


def rebridge(nic, bridge):
    if not bridge_of(nic):
        raise PortError('Endpoint NIC has no existing bridge')
    return ','.join('bridge=' + bridge if part.startswith('bridge=') else part for part in nic.split(','))


def wiring(name, ports, style='sonic'):
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*', name) or not 1 <= ports <= 31:
        raise PortError('Use an alphanumeric/underscore switch name and 1-31 data ports')
    rows = [(n, f'{name}_Eth{4 * (n - 1)}' if style == 'sonic' else f'{name}_port{n}',
             f'net{n}', f'Ethernet{4 * (n - 1)}') for n in range(1, ports + 1)]
    if any(len(bridge) > 15 for _, bridge, _, _ in rows):
        raise PortError('Linux interface names must fit within 15 characters; shorten the switch name')
    return rows


def snippet(rows):
    text = '# Managed by CyberLab switch_ports.py; no host IP addresses.\n'
    for _, bridge, _, _ in rows:
        text += f'\nauto {bridge}\niface {bridge} inet manual\n    ovs_type OVSBridge\n'
    return text


def visible_network(text, rows, owned=False):
    """Append missing cable stanzas to the file Proxmox actually reads for its GUI.

    Preserve existing text, including GUI-reformatted matching bridge stanzas.
    Never adopt or replace a conflicting host interface.
    """
    lines = text.splitlines()
    automatic = {name for line in lines if line.strip().startswith('auto ')
                 for name in line.strip().split()[1:]}
    additions = []
    for _, bridge, _, _ in rows:
        starts = [i for i, line in enumerate(lines) if re.match(r'^iface\s+' + re.escape(bridge) + r'\s', line)]
        if starts:
            if not owned or len(starts) != 1:
                raise PortError('Conflicting or unmanaged host interface: ' + bridge)
            start = starts[0]
            if lines[start].split() != ['iface', bridge, 'inet', 'manual']:
                raise PortError('Cable interface must remain inet manual: ' + bridge)
            options = []
            for line in lines[start + 1:]:
                if re.match(r'^(?:iface|auto|allow-\S+|source|source-directory|mapping)\s', line):
                    break
                if line.strip() and not line.lstrip().startswith('#'):
                    options.append(line.strip())
            if options != ['ovs_type OVSBridge']:
                raise PortError('Cable bridge configuration was changed: ' + bridge)
            if bridge not in automatic:
                additions.append('auto ' + bridge + '\n')
        else:
            additions.append(f'auto {bridge}\niface {bridge} inet manual\n    ovs_type OVSBridge\n')
    if not additions:
        return text
    return text.rstrip('\n') + '\n\n# CyberLab SONiC virtual port cables\n' + '\n'.join(additions)


def connections(values, ports, switch_vmid):
    result = {}
    used = set()
    for value in values:
        match = re.fullmatch(r'([1-9][0-9]*):([1-9][0-9]*):(net(?:[0-9]|[12][0-9]|3[01]))', value)
        if not match:
            raise PortError('Connections must use PORT:VMID:netN, for example 2:1005:net0')
        port, vmid, nic = int(match[1]), int(match[2]), match[3]
        if not 1 <= port <= ports or vmid < 100 or vmid == switch_vmid:
            raise PortError('Invalid endpoint VMID or port')
        if port in result or (vmid, nic) in used:
            raise PortError('A cable can have only one endpoint, and an endpoint only one cable')
        result[port] = (vmid, nic)
        used.add((vmid, nic))
    return result


def plan(args):
    rows = wiring(args.name, args.ports)
    peers = connections(args.connect, args.ports, args.switch_vmid)
    state_file = STATE / (args.name + '.json')
    config_file = SNIPPETS / ('cyberlab-' + args.name + '.cfg')
    old = json.loads(state_file.read_text()) if state_file.exists() else None
    if INTERFACES.with_name(INTERFACES.name + '.new').exists():
        raise PortError('Proxmox has pending network changes in interfaces.new; resolve them first')
    network_original = INTERFACES.read_text()
    if old and (old.get('switch_vmid') != args.switch_vmid or old.get('name') != args.name):
        raise PortError('This switch name already belongs to another VM')
    if old and args.ports < old['ports']:
        raise PortError('Reducing the port count requires manual review; no ports were removed')
    old_style = old.get('legacy_port_naming', old.get('port_naming', 'ordinal')) if old else 'sonic'
    renames = {old_bridge: new_bridge for (_, old_bridge, _, _), (_, new_bridge, _, _)
               in zip(wiring(args.name, old['ports'], old_style), rows)
               if old_bridge != new_bridge} if old else {}
    configured_ports = args.ports
    if config_file.exists():
        candidates = {old['ports'], old.get('previous_ports', old['ports'])} if old else set()
        matched = [count for count in candidates if config_file.read_text() == snippet(wiring(args.name, count, old_style))]
        if not matched:
            raise PortError('Network snippet is unmanaged or was edited; review it before proceeding')
        configured_ports = matched[0]
    network_text = network_original
    if renames:
        # Validate helper-owned old stanzas before renaming their identifiers.
        visible_network(network_text, wiring(args.name, old['ports'], old_style), owned=True)
        for source, target in renames.items():
            network_text = re.sub(r'(?<![A-Za-z0-9_.-])' + re.escape(source) + r'(?![A-Za-z0-9_.-])',
                                  target, network_text)
    network_text = visible_network(network_text, rows, owned=bool(old))
    configs = {int(p.stem): parse_config(p.read_text()) for p in VM_CONFIGS.glob('*.conf')}
    originals = {}
    affected = {vmid for vmid, config in configs.items() if any(
        re.fullmatch(r'net\d+', nic) and bridge_of(value) in renames for nic, value in config.items())}
    for vmid in {args.switch_vmid, *(vmid for vmid, _ in peers.values()), *affected}:
        text = command('qm', 'config', str(vmid)).stdout
        config = parse_config(text)
        if config.get('template') == '1' or config.get('lock'):
            raise PortError(f'VM {vmid} is a template or is locked')
        configs[vmid] = config
        originals[vmid] = text
    switch = configs[args.switch_vmid]
    if bridge_of(switch.get('net0', '')) != args.management_bridge:
        raise PortError('Switch net0 must already be on the selected OOBM management bridge')
    edits, bridges = [], []
    for source in renames:
        inspect_bridge(source, args.switch_vmid)
    # Move every attached endpoint as well as the switch side of each cable.
    for vmid in originals:
        for nic, value in list(configs[vmid].items()):
            if re.fullmatch(r'net\d+', nic) and bridge_of(value) in renames:
                replacement = rebridge(value, renames[bridge_of(value)])
                configs[vmid][nic] = replacement
                edits.append((vmid, nic, replacement))
    for port, bridge, nic, sonic in rows:
        inspect_bridge(bridge, args.switch_vmid)
        bridges.append(bridge)
        previous = switch.get(nic)
        if previous and bridge_of(previous) != bridge:
            raise PortError(f'Switch {nic} is already connected elsewhere; review it before moving it')
        if not previous:
            value = f'e1000e,bridge={bridge},firewall=0'
            edits.append((args.switch_vmid, nic, value))
            switch[nic] = value
        if port in peers:
            vmid, endpoint = peers[port]
            previous = configs[vmid].get(endpoint, '')
            source = bridge_of(previous)
            if source not in (args.source_bridge, bridge):
                raise PortError(f'VM {vmid} {endpoint} must be on {args.source_bridge} or its selected cable; OOBM is not moved')
            if source != bridge:
                value = rebridge(previous, bridge)
                edits.append((vmid, endpoint, value))
                configs[vmid][endpoint] = value
    for bridge in bridges:
        ends = [(vmid, nic) for vmid, config in configs.items() for nic, value in config.items()
                if re.fullmatch(r'net\d+', nic) and bridge_of(value) == bridge]
        if len(ends) > 2:
            raise PortError(f'{bridge} would contain more than two VM NICs: {ends}')
    return dict(rows=rows, edits=edits, originals=originals, config_file=config_file,
                network_original=network_original, network_text=network_text, renames=renames,
                state_file=state_file, state=dict(version=2, name=args.name, port_naming='sonic',
                switch_vmid=args.switch_vmid, ports=args.ports, previous_ports=configured_ports,
                network_layout='main', **({key:old[key] for key in ('topology','lab','management_address','port_plan','ready') if key in old} if old else {}),
                **({'legacy_port_naming': old_style} if renames else {})))


def inspect_bridge(bridge, vmid):
    exists = command('ovs-vsctl', 'br-exists', bridge, check=False)
    if exists.returncode not in (0, 2):
        raise PortError('Unable to inspect OVS bridge ' + bridge)
    if exists.returncode == 0:
        owner = command('ovs-vsctl', 'get', 'Bridge', bridge, 'external_ids:cyberlab_switch_vmid').stdout.strip().strip('"')
        if owner != str(vmid):
            raise PortError('Existing OVS bridge is not owned by this switch: ' + bridge)
        live_ports = command('ovs-vsctl', 'list-ports', bridge).stdout.splitlines()
        if any(not re.fullmatch(r'(?:tap\d+i\d+|fwpr\d+p\d+)', item) for item in live_ports):
            raise PortError('Unexpected non-VM connection on cable ' + bridge)
    return exists.returncode == 0


def atomic_write(path, data, mode=0o600):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix='.' + path.name)
    try:
        with os.fdopen(fd, 'w') as stream:
            stream.write(data)
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def apply(args, work):
    # VMs with NIC edits must be offline. Registering existing cables in the GUI
    # alone needs no guest restart or live network reload.
    for vmid in {vmid for vmid, _, _ in work['edits']}:
        if command('qm', 'status', str(vmid)).stdout.strip() != 'status: stopped':
            raise PortError(f'Shut down VM {vmid} first: qm shutdown {vmid} --timeout 60')
    if INTERFACES.read_text() != work['network_original'] or INTERFACES.with_name(INTERFACES.name + '.new').exists():
        raise PortError('Host network configuration changed after planning; review a new plan')
    backup = STATE / 'backups' / (args.name + '-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:8])
    backup.mkdir(parents=True, mode=0o700, exist_ok=False)
    for vmid, text in work['originals'].items():
        atomic_write(backup / (str(vmid) + '.conf'), text)
    atomic_write(backup / 'interfaces', work['network_original'])
    for label in ('config_file', 'state_file'):
        path = work[label]
        if path.exists():
            atomic_write(backup / path.name, path.read_text())
    print('Original configuration backup:', backup, flush=True)
    # Record ownership before mutations. A partial failure is resumable using the
    # same command; do not erase bridges or overwrite full Proxmox configuration.
    atomic_write(work['state_file'], json.dumps(work['state'], indent=2) + '\n')
    if work['network_text'] != work['network_original']:
        atomic_write(INTERFACES, work['network_text'], mode=INTERFACES.stat().st_mode & 0o777)
    # Migrate only the verified helper-owned legacy snippet; never source the
    # same bridge twice. Existing OVS objects and VM connections stay in place.
    work['config_file'].unlink(missing_ok=True)
    for port, bridge, _, _ in work['rows']:
        command('ovs-vsctl', '--may-exist', 'add-br', bridge, '--', 'set', 'Bridge', bridge,
                f'external_ids:cyberlab_switch_vmid={args.switch_vmid}', f'external_ids:cyberlab_port={port}')
        command('ip', 'link', 'set', 'dev', bridge, 'up')
    for vmid, nic, value in work['edits']:
        command('qm', 'set', str(vmid), '--' + nic, value)
    if work['renames']:
        for file in VM_CONFIGS.glob('*.conf'):
            if any(re.fullmatch(r'net\d+', nic) and bridge_of(value) in work['renames']
                   for nic, value in parse_config(file.read_text()).items()):
                raise PortError('An old cable is still referenced by ' + file.name + '; retry after reviewing VM configuration')
        for old_bridge in work['renames']:
            if inspect_bridge(old_bridge, args.switch_vmid):
                if command('ovs-vsctl', 'list-ports', old_bridge).stdout.strip():
                    raise PortError('Old cable still has live ports; review before removing: ' + old_bridge)
                command('ovs-vsctl', '--if-exists', 'del-br', old_bridge)
        completed = dict(work['state'])
        completed.pop('legacy_port_naming', None)
        atomic_write(work['state_file'], json.dumps(completed, indent=2) + '\n')
    print('Applied. Start the selected VMs, then configure the SONiC data ports/VLANs.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--switch-vmid', type=int, default=1901)
    parser.add_argument('--name', default='SW_LAN1')
    parser.add_argument('--ports', type=int, default=2)
    parser.add_argument('--management-bridge', default='lab1_oobm')
    parser.add_argument('--source-bridge', default='lab1_lan1')
    parser.add_argument('--connect', action='append', default=[], metavar='PORT:VMID:netN')
    parser.add_argument('--apply', action='store_true', help='Apply the plan; VMs with NIC changes must be stopped')
    args = parser.parse_args()
    try:
        if args.switch_vmid < 100:
            raise PortError('Invalid switch VMID')
        if args.apply:
            if not hasattr(os, 'geteuid') or os.geteuid() != 0:
                raise PortError('Apply requires root on the Proxmox host')
            import fcntl
            with open('/run/lock/cyberlab-switch-ports.lock', 'a') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                work = plan(args)
                display(args, work)
                apply(args, work)
        else:
            display(args, plan(args))
    except (PortError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        print('Switch port setup failed: ' + str(exc), file=sys.stderr)
        return 1
    return 0


def display(args, work):
    print('APPLY' if args.apply else 'DRY RUN - no changes')
    print('Port  OVS cable         Proxmox NIC  SONiC port (Force10-S6000)')
    for port, bridge, nic, sonic in work['rows']:
        print(f'{port:<5} {bridge:<17} {nic:<12} {sonic}')
    for vmid, nic, value in work['edits']:
        print(f'VM {vmid}: {nic} -> {bridge_of(value)}')
    for source, target in work['renames'].items():
        print(f'Rename cable: {source} -> {target}')
    print(f'Management remains on net0 / {args.management_bridge}.')


if __name__ == '__main__':
    sys.exit(main())

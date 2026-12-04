"""Clean the factory VS routing example, preserving platform/QoS configuration."""
import copy
import ipaddress
import json
import re
from pathlib import Path
import subprocess
import socket
import time
import sys
import traceback

EXPECTED_PORTS = {f'Ethernet{n}' for n in range(0, 128, 4)}
RELOAD_NOT_READY = (
    'System is not up. Retry later or use -f to avoid system checks',
    'SwSS container is not ready. Retry later or use -f to avoid system checks',
)


def load_plan():
    plan = json.loads(Path(__file__).with_name('port-plan.json').read_text())
    rows = plan.get('ports', [])
    if plan.get('version') != 1 or len(rows) != 20:
        raise ValueError('Expected version 1 port plan with 20 ports')
    roles = set()
    for number, row in enumerate(rows, 1):
        if row.get('port') != number or row.get('ethernet') != f'Ethernet{4*(number-1)}' or row.get('vlan') not in (100,200,300):
            raise ValueError('Invalid SONiC port plan')
        if row.get('role'):
            pair = (row['role'], row.get('nic'))
            if pair in roles or not re.fullmatch(r'net(?:[0-9]|[12][0-9]|3[01])', str(row.get('nic',''))) or row.get('variable') not in ('BRIDGE','BRIDGE2','LAN_BRIDGE','LAN_BRIDGE1','LAN3_BRIDGE'):
                raise ValueError('Duplicate role/NIC or invalid bridge variable')
            roles.add(pair)
    return rows


def switch_settings(lan, address=None):
    if type(lan) is not int or not 1 <= lan <= 99:
        raise ValueError('Switch number must be 1..99')
    address = address or ('172.20.0.201' if lan == 1 else None)
    try:
        ip = ipaddress.IPv4Address(address)
    except (ValueError, TypeError):
        raise ValueError('Specify a management IPv4 address in 172.20.0.0/24') from None
    if ip not in ipaddress.IPv4Network('172.20.0.0/24') or int(str(ip).split('.')[-1]) in (0,1,2,255):
        raise ValueError('Management IP must be a free host in 172.20.0.0/24, excluding .1 and .2')
    return dict(name=f'SW_LAN{lan}', hostname=f'SW-LAN{lan}',
                address=str(ip), vlan=100)


def reload_config(timeout=300):
    """Retry only upstream pre-reload boot guards; never bypass system checks."""
    deadline = time.monotonic() + timeout
    while True:
        result = subprocess.run(['config', 'reload', '-y'], text=True, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, timeout=600)
        output = result.stdout or ''
        print(output, end='' if output.endswith('\n') else '\n', flush=True)
        if result.returncode == 0:
            return
        reason = next((message for message in RELOAD_NOT_READY if message in output.splitlines()), None)
        if result.returncode != 1 or reason is None:
            # Keep full command output in bootstrap.log; surface a bounded summary.
            lines = [line.strip() for line in output.splitlines() if line.strip()]
            detail = ' | '.join(lines[-5:])[-1200:] or 'no command output'
            raise RuntimeError(f'config reload failed (exit {result.returncode}): {detail}')
        if time.monotonic() >= deadline:
            raise RuntimeError(f'config reload was not ready within {timeout}s: {reason}')
        print('Waiting for SONiC boot / SwSS readiness before config reload...', flush=True)
        time.sleep(5)


def wait_for_config(timeout=300):
    """The login/getty can be available before first-boot ConfigDB initialization."""
    deadline = time.monotonic() + timeout
    reason = 'ConfigDB has not been read yet'
    while True:
        try:
            data = json.loads(subprocess.check_output(
                ['sonic-cfggen', '-d', '--print-data'], text=True, timeout=20))
            sku = data.get('DEVICE_METADATA', {}).get('localhost', {}).get('hwsku')
            ports = data.get('PORT', {})
            if sku and sku != 'Force10-S6000':
                raise ValueError(f'Unsupported HwSKU {sku!r}; expected Force10-S6000. No configuration changed.')
            if sku == 'Force10-S6000' and set(ports) == EXPECTED_PORTS:
                return data
            reason = f'HwSKU={sku!r}, ports={len(ports)}/32'
        except (subprocess.SubprocessError, OSError, json.JSONDecodeError) as error:
            reason = 'ConfigDB read unavailable: ' + type(error).__name__
        if time.monotonic() >= deadline:
            raise RuntimeError(f'ConfigDB did not become ready within {timeout}s: {reason}. No configuration changed.')
        print('Waiting for first-boot ConfigDB: ' + reason, flush=True)
        time.sleep(5)


def clean_config(original, lan=1, address=None):
    settings = switch_settings(lan, address)
    config = copy.deepcopy(original)
    metadata = config.get('DEVICE_METADATA', {}).get('localhost', {})
    if metadata.get('hwsku') != 'Force10-S6000':
        raise ValueError(f'Unsupported HwSKU {metadata.get("hwsku")!r}; expected Force10-S6000')
    ports = config.get('PORT', {})
    if set(ports) != EXPECTED_PORTS:
        raise ValueError('Incomplete or unsupported SONiC PORT table; expected Ethernet0,4,...124')
    for table in list(config):
        if (table.startswith(('BGP_', 'VLAN', 'PORTCHANNEL', 'LOOPBACK_', 'VXLAN_', 'VNET', 'ACL_', 'MIRROR_'))
                or table in {'INTERFACE', 'DEVICE_NEIGHBOR', 'DEVICE_NEIGHBOR_METADATA',
                             'STATIC_ROUTE', 'MGMT_INTERFACE', 'MGMT_VRF_CONFIG', 'VRF'}):
            del config[table]
    metadata['hostname'] = settings['hostname']
    metadata.pop('bgp_asn', None)
    plan = load_plan()
    enabled = {row['ethernet'] for row in plan}
    for port, data in ports.items():
        data['mode'] = 'access'
        data['admin_status'] = 'up' if port in enabled else 'down'
    config['MGMT_PORT'] = {'eth0': {'admin_status': 'up', 'alias': 'Management0'}}
    config['MGMT_INTERFACE'] = {f'eth0|{settings["address"]}/24': {}}
    config['VLAN'] = {f'Vlan{vlan}': {'vlanid': str(vlan)} for vlan in (100,200,300)}
    config['VLAN_MEMBER'] = {f'Vlan{row["vlan"]}|{row["ethernet"]}': {'tagging_mode': 'untagged'} for row in plan}
    return config


def main(lan=1, address=None):
    settings = switch_settings(lan, address)
    # Only called on a newly created VM by the host serial bootstrap.
    version = Path('/etc/sonic/sonic_version.yml').read_text()
    if '202605.1293322-5febf156d' not in version:
        raise RuntimeError('Image differs from the tested Azure VS build 1293322')
    print('Checking first-boot ConfigDB readiness...', flush=True)
    current = wait_for_config()
    cleaned = clean_config(current, lan, address)
    root = Path('/var/lib/cyberlab')
    root.mkdir(mode=0o700, exist_ok=True)
    backup = root / 'factory-config.json'
    if not backup.exists():
        backup.write_text(json.dumps(current, indent=2) + '\n')
        backup.chmod(0o600)
    target = Path('/etc/sonic/config_db.json')
    temp = target.with_suffix('.cyberlab.tmp')
    temp.write_text(json.dumps(cleaned, indent=2) + '\n')
    temp.chmod(0o600)
    temp.replace(target)
    print('Reloading VLAN 100/200/300 and OOBM configuration...', flush=True)
    reload_config()
    subprocess.run(['systemctl', 'enable', '--now', 'ssh'], check=True)
    subprocess.run(['config', 'save', '-y'], check=True, timeout=60)
    actual = json.loads(subprocess.check_output(['sonic-cfggen', '-d', '--print-data'], text=True))
    if any(actual.get(key) for key in ('INTERFACE', 'BGP_NEIGHBOR', 'LOOPBACK_INTERFACE', 'VLAN_INTERFACE')):
        raise RuntimeError('Factory routing configuration remains')
    if actual.get('VLAN') != cleaned['VLAN'] or actual.get('VLAN_MEMBER') != cleaned['VLAN_MEMBER']:
        raise RuntimeError('VLAN 100/200/300 access membership mismatch')
    if actual.get('MGMT_INTERFACE') != cleaned['MGMT_INTERFACE']:
        raise RuntimeError('Management configuration mismatch')
    if any(p.get('mode') != 'access' for p in actual['PORT'].values()):
        raise RuntimeError('Not all data ports are in access mode')
    subprocess.run(['systemctl', 'is-active', '--quiet', 'ssh'], check=True)
    subprocess.run(['ip', '-4', 'address', 'show', 'dev', 'eth0'], check=True)
    for attempt in range(60):
        try:
            with socket.create_connection((settings['address'], 22), timeout=2):
                break
        except OSError:
            if attempt == 59:
                raise RuntimeError('SSH is not accepting TCP connections on the management IP')
            time.sleep(1)
    print('CYBERLAB_SONIC_READY')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--lan', type=int, default=1)
    parser.add_argument('--management-ip')
    args = parser.parse_args()
    try:
        main(args.lan, args.management_ip)
    except Exception as error:
        traceback.print_exc()
        print(f'CYBERLAB_SONIC_ERROR: {type(error).__name__}: {error}', flush=True)
        sys.exit(1)

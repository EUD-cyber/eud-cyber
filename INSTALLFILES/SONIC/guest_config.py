"""Clean the factory VS routing example, preserving platform/QoS configuration."""
import copy
import json
from pathlib import Path
import subprocess
import socket
import time


def clean_config(original):
    config = copy.deepcopy(original)
    metadata = config.get('DEVICE_METADATA', {}).get('localhost', {})
    if metadata.get('hwsku') != 'Force10-S6000':
        raise ValueError('This installer requires the tested Force10-S6000 VS profile')
    ports = config.get('PORT', {})
    if not ports or any(not name.startswith('Ethernet') for name in ports):
        raise ValueError('Invalid SONiC PORT table')
    for table in list(config):
        if (table.startswith(('BGP_', 'VLAN', 'PORTCHANNEL', 'LOOPBACK_', 'VXLAN_', 'VNET', 'ACL_', 'MIRROR_'))
                or table in {'INTERFACE', 'DEVICE_NEIGHBOR', 'DEVICE_NEIGHBOR_METADATA',
                             'STATIC_ROUTE', 'MGMT_INTERFACE', 'MGMT_VRF_CONFIG', 'VRF'}):
            del config[table]
    metadata['hostname'] = 'SW-LAN1'
    metadata.pop('bgp_asn', None)
    for data in ports.values():
        data['mode'] = 'access'
        data['admin_status'] = 'up'
    config['MGMT_PORT'] = {'eth0': {'admin_status': 'up', 'alias': 'Management0'}}
    config['MGMT_INTERFACE'] = {'eth0|172.20.0.201/24': {}}
    config['VLAN'] = {'Vlan100': {'vlanid': '100'}}
    config['VLAN_MEMBER'] = {f'Vlan100|{port}': {'tagging_mode': 'untagged'} for port in ports}
    return config


def main():
    # Only called on a newly created VM by the host serial bootstrap.
    version = Path('/etc/sonic/sonic_version.yml').read_text()
    if '202605.1293322-5febf156d' not in version:
        raise RuntimeError('Image differs from the tested Azure VS build 1293322')
    current = json.loads(subprocess.check_output(['sonic-cfggen', '-d', '--print-data'], text=True))
    cleaned = clean_config(current)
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
    subprocess.run(['config', 'reload', '-y'], check=True, timeout=600)
    subprocess.run(['systemctl', 'enable', '--now', 'ssh'], check=True)
    subprocess.run(['config', 'save', '-y'], check=True, timeout=60)
    actual = json.loads(subprocess.check_output(['sonic-cfggen', '-d', '--print-data'], text=True))
    if any(actual.get(key) for key in ('INTERFACE', 'BGP_NEIGHBOR', 'LOOPBACK_INTERFACE', 'VLAN_INTERFACE')):
        raise RuntimeError('Factory routing configuration remains')
    if actual.get('VLAN') != cleaned['VLAN'] or actual.get('VLAN_MEMBER') != cleaned['VLAN_MEMBER']:
        raise RuntimeError('VLAN 100 access membership mismatch')
    if actual.get('MGMT_INTERFACE') != cleaned['MGMT_INTERFACE']:
        raise RuntimeError('Management configuration mismatch')
    if any(p.get('mode') != 'access' for p in actual['PORT'].values()):
        raise RuntimeError('Not all data ports are in access mode')
    subprocess.run(['systemctl', 'is-active', '--quiet', 'ssh'], check=True)
    subprocess.run(['ip', '-4', 'address', 'show', 'dev', 'eth0'], check=True)
    for attempt in range(60):
        try:
            with socket.create_connection(('172.20.0.201', 22), timeout=2):
                break
        except OSError:
            if attempt == 59:
                raise RuntimeError('SSH is not accepting TCP connections on the management IP')
            time.sleep(1)
    print('CYBERLAB_SONIC_READY')


if __name__ == '__main__':
    main()

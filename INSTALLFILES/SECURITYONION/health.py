#!/usr/bin/env python3
"""Image contract and runtime health; nonzero means deployment is NOT ready."""
import json
from pathlib import Path
import subprocess


def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True, timeout=120).stdout


def main():
    marker = json.loads(Path('/etc/cyberlab/securityonion-image.json').read_text())
    if marker.get('version') != Path('/etc/soversion').read_text().strip():
        raise RuntimeError('Actual Security Onion version differs from image manifest')
    if not Path('/root/success').is_file() or Path('/root/failure').exists():
        raise RuntimeError('Security Onion setup has not succeeded')
    hostname = run('hostname', '-s').strip().lower()
    if not Path(f'/opt/so/saltstack/local/pillar/minions/{hostname}_standalone.sls').is_file():
        raise RuntimeError('Expected a standalone node')
    links = json.loads(run('ip', '-j', 'address', 'show'))
    devices = {link['ifname']: link for link in links}
    # Fixed PCI order, not MAC-bound connection profiles; no cloud-init rewriting SO identity.
    for name in ('ens18', 'ens19', 'ens20'):
        if name not in devices:
            raise RuntimeError('Missing contracted interface: ' + name)
    management = devices['ens18']['addr_info']
    if not any(a.get('local') == '172.20.0.30' and a.get('prefixlen') == 24 for a in management):
        raise RuntimeError('Management must be 172.20.0.30/24 on ens18')
    for name in ('ens19', 'ens20'):
        if devices[name].get('addr_info'):
            raise RuntimeError('Sensor NIC must have no IPv4 or IPv6 address: ' + name)
    if set(Path('/sys/class/net/bond0/bonding/slaves').read_text().split()) != {'ens19', 'ens20'}:
        raise RuntimeError('Security Onion bond0 must capture both sensor NICs')
    if devices.get('bond0', {}).get('addr_info') or 'bond0' not in devices:
        raise RuntimeError('Capture bond0 must exist and have no IP addresses')
    routes = json.loads(run('ip', '-j', 'route', 'show', 'default'))
    if len(routes) != 1 or routes[0].get('gateway') != '172.20.0.2' or routes[0].get('dev') != 'ens18':
        raise RuntimeError('Expected only the OOBM default route via 172.20.0.2')
    run('/usr/sbin/so-status', '-q')
    run('curl', '--fail', '--silent', '--insecure', '--max-time', '15', 'https://127.0.0.1/')


if __name__ == '__main__':
    main()

"""LAN4 foundation for newly generated Single OPNsense configurations."""
import argparse
import importlib.util
import os
from pathlib import Path
import tempfile
import uuid
import xml.etree.ElementTree as ET


def android_mac(lab):
    if type(lab) is not int or not 1 <= lab <= 16:
        raise ValueError('Lab must be 1..16')
    return f'02:cb:04:00:00:{lab:02x}'


def prepare_bridge(lab, **kwargs):
    helper = Path(__file__).resolve().parents[1] / 'OT-SRV01/lan3.py'
    spec = importlib.util.spec_from_file_location('isolated_bridge', helper)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.prepare(lab, network=4, **kwargs)


def fields(parent, values):
    for key, value in values.items():
        ET.SubElement(parent, key).text = value
    return parent


def rule(action, interface, source, destination, description, protocol=None, port=None):
    node = fields(ET.Element('rule'), dict(type=action, interface=interface,
                  ipprotocol='inet', quick='1', log='1', descr=description))
    if protocol:
        fields(node, {'protocol': protocol})
    fields(ET.SubElement(node, 'source'), source)
    dest = fields(ET.SubElement(node, 'destination'), destination)
    if port:
        fields(dest, {'port': str(port)})
    return node


def add_lan4(path, lab):
    """Only edit a fresh generated file; refuse existing/mobile service conflicts."""
    mac = android_mac(lab)
    path = Path(path)
    original = path.read_bytes()
    root = ET.fromstring(original)
    interfaces, filters = root.find('interfaces'), root.find('filter')
    if interfaces is None or filters is None or interfaces.find('opt3/if') is None:
        raise ValueError('LAN4 requires the existing LAN3/net4 gateway first')
    if interfaces.find('opt4') is not None or any(n.text == 'vtnet5' for n in interfaces.findall('*/if')):
        raise ValueError('LAN4/opt4 already exists; no configuration changed')
    if root.find('dnsmasq') is not None or root.find('dhcpd/opt4') is not None:
        raise ValueError('Existing DHCP configuration; refusing to replace it')
    fields(ET.SubElement(interfaces, 'opt4'), dict(enable='1', if_='vtnet5'))
    interface = interfaces.find('opt4')
    interface.find('if_').tag = 'if'
    fields(interface, dict(descr='LAN4/Mobile', ipaddr='192.168.4.1', subnet='24'))

    # OPNsense 25.7 Dnsmasq model 1.0.8. DHCP only: Unbound keeps DNS port 53.
    dns = fields(ET.SubElement(root, 'dnsmasq', version='1.0.8'),
                 dict(enable='1', interface='opt4', port='0', strictbind='1', no_ident='1'))
    fields(ET.SubElement(dns, 'dhcp'), dict(authoritative='1', default_fw_rules='1',
           log_dhcp='1', enable_ra='0', fqdn='1', local='1'))
    fields(ET.SubElement(dns, 'dhcp_ranges', uuid=str(uuid.uuid4())),
           dict(interface='opt4', start_addr='192.168.4.40', end_addr='192.168.4.199',
                subnet_mask='255.255.255.0', lease_time='3600', domain_type='range',
                description='CyberLab LAN4 DHCP'))
    fields(ET.SubElement(dns, 'hosts', uuid=str(uuid.uuid4())),
           dict(host='android01', ip='192.168.4.40', hwaddr=mac, descr='CyberLab Android01'))
    for option in ('3', '6'):
        fields(ET.SubElement(dns, 'dhcp_options', uuid=str(uuid.uuid4())),
               dict(type='set', interface='opt4', option=option, value='192.168.4.1', force='1'))

    # Prepend ingress blocks so old data-zone allow-any rules cannot reach LAN4.
    for index, zone in enumerate(('lan', 'opt1', 'opt2', 'opt3')):
        filters.insert(index, rule('block', zone, {'any': None}, {'network': 'opt4'},
                                   'Isolate LAN4 from ' + zone))
    for protocol in ('udp', 'tcp'):
        filters.append(rule('pass', 'opt4', {'network': 'opt4'}, {'address': '192.168.4.1'},
                            'LAN4 DNS to gateway', protocol, 53))
    filters.append(rule('pass', 'opt4', {'network': 'opt4'}, {'address': '192.168.4.1'},
                        'LAN4 gateway ping', 'icmp'))
    # Block the firewall itself (including its public address), lab and upstream
    # private networks before opening web/NTP to the Internet. Default deny ends it.
    for destination in ({'network': '(self)'}, {'address': '10.0.0.0/8'},
                        {'address': '172.16.0.0/12'}, {'address': '192.168.0.0/16'},
                        {'address': '169.254.0.0/16'}):
        filters.append(rule('block', 'opt4', {'network': 'opt4'}, destination, 'LAN4 private/management isolation'))
    for protocol, port in (('tcp', 80), ('tcp', 443), ('udp', 123)):
        filters.append(rule('pass', 'opt4', {'network': 'opt4'}, {'any': None},
                            'LAN4 Internet web/NTP', protocol, port))
    # No IPv6 address, RA, DHCPv6 or IPv6 pass rules are introduced.
    ET.indent(root, space='  ')
    fd, temporary = tempfile.mkstemp(prefix='.mobile-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            ET.ElementTree(root).write(stream, encoding='utf-8', xml_declaration=True)
        os.chmod(temporary, path.stat().st_mode & 0o777)
        if path.read_bytes() != original:
            raise ValueError('Configuration changed during generation')
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('bridge', 'opnsense'))
    parser.add_argument('--lab', type=int, required=True)
    parser.add_argument('--file', type=Path)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    try:
        if args.command == 'bridge':
            print(prepare_bridge(args.lab, apply=args.apply))
        elif args.file:
            add_lan4(args.file, args.lab)
        else:
            raise ValueError('--file is required for opnsense')
    except (ValueError, OSError) as exc:
        parser.exit(1, f'LAN4 preparation stopped: {exc}\n')

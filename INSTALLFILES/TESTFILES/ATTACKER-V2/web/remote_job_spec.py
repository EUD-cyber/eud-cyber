"""Allowlisted remote execution contracts. No commands, paths or environment input."""
import ipaddress

DISCOVERY = 'phase-01-discovery'
RUNTIME_LIMIT = 100
PRIVATE = tuple(ipaddress.ip_network(net) for net in ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16'))


def discovery_parameters(value):
    if not isinstance(value, dict) or set(value) != {'subnet'}:
        raise ValueError('P01 requires exactly one explicit private IPv4 subnet.')
    subnet = value['subnet']
    if not isinstance(subnet, str) or len(subnet) > 32:
        raise ValueError('Invalid discovery subnet.')
    network = ipaddress.ip_network(subnet, strict=True)
    if (network.version != 4 or not 24 <= network.prefixlen <= 32
            or str(network) != subnet or not any(network.subnet_of(net) for net in PRIVATE)):
        raise ValueError('Use one canonical RFC1918 IPv4 CIDR of /24 or smaller.')
    return {'subnet': str(network)}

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


WEB = 'phase-02-web'
ACCESS = 'phase-03-access'
PHASES = {DISCOVERY: '01', WEB: '02', ACCESS: '03'}


def phase_parameters(operation, value):
    if operation == DISCOVERY:
        return discovery_parameters(value)
    if not isinstance(operation, str) or operation not in PHASES or not isinstance(value, dict):
        raise ValueError('Unsupported remote phase.')
    # Use the same metadata and scenario validation as the local Slave form.
    from pathlib import Path
    from reports import read_metadata
    from scenario_model import catalogue, validate
    caps = catalogue(Path(__file__).resolve().parents[1] / 'scripts', read_metadata)
    pid = PHASES[operation]
    data = dict(value)
    dry = data.pop('dry_run', False)
    if type(dry) is not bool:
        raise ValueError('Invalid dry run.')
    definition = validate({'version': 1, 'name': 'Remote standalone',
        'target_mode': 'fixed', 'profile': {'mode': 'normal'},
        'phases': [{'id': pid, 'parameters': data}]}, caps)
    return dict(definition['phases'][0]['parameters'], dry_run=dry)


def runtime_credentials(operation, value):
    if not isinstance(value, dict) or set(value) - {'password'}:
        raise ValueError('Only execution-time password input is supported.')
    if operation != ACCESS and value:
        raise ValueError('This phase takes no credentials.')
    if value and (not isinstance(value['password'], str) or len(value['password']) > 4096 or '\x00' in value['password']):
        raise ValueError('Invalid execution-time credentials.')
    return dict(value)

#!/usr/bin/env python3
"""Render the self-contained Wazuh cloud-init snippet without a host YAML dependency."""
import argparse
import base64
import json
from pathlib import Path
import re


def render(root, enabled=True, target_host='vulnsrv01'):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.-]{0,252}', target_host):
        raise ValueError('Invalid WAZUH_ML_TARGET_HOST')
    root = Path(root)
    sources = {
        '__WAZUH_ML_HELPER_B64__': root / 'WAZUH/wazuh_ml.py',
        '__WAZUH_ML_ASSETS_B64__': root / 'WAZUH/ml-assets.json',
        '__WAZUH_DETECTOR_IMPORT_B64__': root / 'TESTFILES/WAZUH-DETECTION/install-detector.py',
        '__WAZUH_SSH_DETECTOR_B64__': root / 'TESTFILES/WAZUH-DETECTION/ssh-auth-volume/detector.json',
    }
    text = (root / 'WAZUH/WAZUH_userdata.yaml').read_text()
    for marker, source in sources.items():
        if text.count(marker) != 1:
            raise ValueError('Missing or duplicate cloud-init marker: ' + marker)
        text = text.replace(marker, base64.b64encode(source.read_bytes()).decode())
    config = json.dumps({'enabled': enabled, 'target_host': target_host}).encode()
    text = text.replace('__WAZUH_ML_CONFIG_B64__', base64.b64encode(config).decode())
    if '__WAZUH_' in text:
        raise ValueError('Unresolved cloud-init marker')
    return text


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--enabled', choices=('0', '1'), default='1')
    parser.add_argument('--target-host', default='vulnsrv01')
    args = parser.parse_args()
    args.destination.write_text(render(Path(__file__).resolve().parents[1],
                                       args.enabled == '1', args.target_host))

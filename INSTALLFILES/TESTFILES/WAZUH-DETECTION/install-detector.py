#!/usr/bin/env python3
"""Import a local detector template. Never starts, stops or replaces a detector."""
import argparse
import base64
import getpass
import json
import os
from pathlib import Path
import re
import ssl
import sys
import urllib.error
import urllib.request
import urllib.parse

API = '/_plugins/_anomaly_detection/detectors'


class DetectionError(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Client:
    def __init__(self, password, url='https://127.0.0.1:9200',
                 ca='/etc/wazuh-indexer/export/ca.pem'):
        if not url.startswith('https://'):
            raise DetectionError('Indexer URL must use HTTPS')
        self.url = url.rstrip('/')
        self.authorization = 'Basic ' + base64.b64encode(('admin:' + password).encode()).decode()
        self.opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), NoRedirect(),
            urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=ca)))

    def request(self, method, path, body=None, allow404=False):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(self.url + path, data=data, method=method,
                                     headers={'Authorization': self.authorization,
                                              'Content-Type': 'application/json'})
        try:
            with self.opener.open(req, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            if allow404 and exc.code == 404:
                return {}
            # Responses may contain sensitive request details. Report status only.
            raise DetectionError('Indexer HTTP ' + str(exc.code) + ' for ' + method + ' ' + path) from None


def admin_password():
    export = Path('/etc/wazuh-indexer/export/credentials.env')
    if export.is_file():
        for line in export.read_text().splitlines():
            if line.startswith('WAZUH_INDEXER_ADMIN_PASSWORD='):
                return line.split('=', 1)[1].strip().strip('\'"')
    return getpass.getpass('Wazuh Indexer admin password: ')


def render_template(template, target_host):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.-]{0,252}', target_host):
        raise DetectionError('Invalid target hostname')
    text = Path(template).read_text()
    config = json.loads(text.replace('__TARGET_HOST__', target_host))
    if '__' in json.dumps(config):
        raise DetectionError('Template contains unresolved placeholders')
    if not config.get('name') or not config.get('indices') or not config.get('feature_attributes'):
        raise DetectionError('Invalid detector template')
    return config


def comparable(config):
    result = dict(config)
    result['feature_attributes'] = [
        {key: value for key, value in f.items() if key != 'feature_id'}
        for f in config.get('feature_attributes', [])]
    return result


def normalize_query(value):
    """Remove only OpenSearch's neutral serialization defaults, retaining real filters."""
    if isinstance(value, list):
        return [normalize_query(item) for item in value]
    if not isinstance(value, dict):
        return value
    result = {}
    for key, child in value.items():
        if (key == 'boost' and child == 1) or (key == 'adjust_pure_negative' and child is True):
            continue
        if key in ('term', 'match_phrase'):
            fields = {}
            for field, argument in child.items():
                argument = normalize_query(argument)
                if isinstance(argument, dict):
                    argument = {k: v for k, v in argument.items()
                                if not ((k == 'slop' and v == 0) or
                                        (k == 'zero_terms_query' and v == 'NONE'))}
                    if set(argument) == {'value'}:
                        argument = argument['value']
                    elif set(argument) == {'query'}:
                        argument = argument['query']
                fields[field] = argument
            result[key] = fields
        else:
            result[key] = normalize_query(child)
        if key == 'filter' and isinstance(result[key], list):
            result[key] = sorted(result[key], key=lambda item: json.dumps(item, sort_keys=True))
    return result


def ensure_detector(client, config, check_only=False):
    version = client.request('GET', '/')['version']['number']
    if version != '3.6.0':
        raise DetectionError('Expected OpenSearch 3.6.0; found ' + version)
    # Paginate; do not silently create a duplicate if a catalogue grows past one page.
    matches = []
    offset = 0
    while True:
        response = client.request('POST', API + '/_search',
                                  {'size': 100, 'from': offset, 'query': {'match_all': {}}}, allow404=True)
        hits = response.get('hits', {}).get('hits', [])
        matches.extend(hit for hit in hits if hit.get('_source', {}).get('name') == config['name'])
        if len(hits) < 100:
            break
        offset += 100
    if len(matches) > 1:
        raise DetectionError('Multiple detectors with the same name; resolve manually')
    if matches:
        old = comparable(matches[0]['_source'])
        wanted = comparable(config)
        # OpenSearch normalizes queries and inserts defaults. Compare stable fields;
        # never PUT over an operator's detector or stop a running job on a repeat run.
        for key in ('time_field', 'indices', 'detection_interval', 'window_delay', 'shingle_size'):
            if old.get(key) != wanted.get(key):
                raise DetectionError('Existing detector differs at ' + key + '; no changes made')
        if normalize_query(old.get('filter_query', {})) != normalize_query(wanted['filter_query']):
            raise DetectionError('Existing detector has a different filter; no changes made')
        features = old.get('feature_attributes', [])
        if len(features) != len(wanted['feature_attributes']) or any(
            a.get('aggregation_query') != b.get('aggregation_query') or
            a.get('feature_enabled') != b.get('feature_enabled')
            for a, b in zip(features, wanted['feature_attributes'])
        ):
            raise DetectionError('Existing detector has different features; no changes made')
        if str(old.get('imputation_option', {}).get('method', '')).lower() != str(
                wanted.get('imputation_option', {}).get('method', '')).lower():
            raise DetectionError('Existing detector has a different imputation method; no changes made')
        return matches[0]['_id'], False
    # OpenSearch 3.6 rejects creation against an empty source, even with a
    # valid template. Defer only this condition; API/permission errors still fail.
    indices = ','.join(urllib.parse.quote(index, safe='*-_.') for index in config['indices'])
    count = client.request('GET', '/' + indices + '/_count?ignore_unavailable=true&allow_no_indices=true')
    if count.get('_shards', {}).get('failed', 0):
        raise DetectionError('Source document count failed on one or more shards')
    if count['count'] == 0:
        return None, False
    if check_only:
        raise DetectionError('Prepared detector is missing')
    created = client.request('POST', API, config)
    detector_id = created.get('_id')
    if not detector_id:
        raise DetectionError('Create response did not contain a detector ID')
    # No _start request is issued.
    return detector_id, True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('template', type=Path, help='Local detector.json file')
    parser.add_argument('--target-host', default='vulnsrv01')
    parser.add_argument('--url', default='https://127.0.0.1:9200')
    parser.add_argument('--ca', default='/etc/wazuh-indexer/export/ca.pem')
    parser.add_argument('--check', action='store_true', help='Verify existence without creating or changing anything')
    args = parser.parse_args()
    try:
        client = Client(admin_password(), args.url, args.ca)
        detector_id, created = ensure_detector(client, render_template(args.template, args.target_host), args.check)
        print(json.dumps({'detector_id': detector_id, 'created': created, 'start_requested': False,
                          'status': 'prepared' if detector_id else 'waiting_for_source_data'}))
        return 0
    except Exception as exc:
        message = str(exc) if isinstance(exc, DetectionError) else type(exc).__name__
        print('Detector import failed: ' + message, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())

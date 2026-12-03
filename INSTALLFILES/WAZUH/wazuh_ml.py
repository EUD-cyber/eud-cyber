#!/usr/bin/env python3
"""Provision pinned ML plugins, fix RC2 agent URLs, prepare (never start) a detector."""
import argparse
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from zipfile import ZipFile

SHARE = Path('/usr/local/share/cyberlab/wazuh-ml')
STATE = Path('/var/lib/wazuh5x/ml')
CACHE = Path('/var/cache/cyberlab/wazuh-ml')
CONFIG = Path('/etc/cyberlab/wazuh-ml.json')
DASHBOARD = Path('/usr/share/wazuh-dashboard')
INDEXER = Path('/usr/share/wazuh-indexer')
UNIT_DIR = Path('/etc/systemd/system')

DETECTOR_SERVICE = '''[Unit]
Description=Prepare the CyberLab SSH detector after source data arrives
After=network-online.target wazuh-indexer.service
ConditionPathExists=/var/lib/wazuh5x/ml/ssh-detector.pending

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/wazuh5x-ml prepare
TimeoutStartSec=180
UMask=0077
'''
DETECTOR_TIMER = '''[Unit]
Description=Retry pending CyberLab SSH detector preparation

[Timer]
OnBootSec=2min
OnUnitActiveSec=1min
Unit=wazuh5x-detector-prepare.service

[Install]
WantedBy=timers.target
'''


class SetupError(Exception):
    pass


def digest(data):
    return hashlib.sha256(data).hexdigest()


def atomic_write(path, data, mode=0o600):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.' + path.name + '.', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def download(name, asset, cache=CACHE):
    path = Path(cache) / name
    if path.is_file() and digest(path.read_bytes()) == asset['sha256']:
        return path
    # The lock file is shipped in cloud-init; no mutable remote checksum is trusted.
    if not asset['url'].startswith('https://'):
        raise SetupError('Asset URL must use HTTPS')
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.' + name + '.', dir=path.parent)
    try:
        sha = hashlib.sha256()
        size = 0
        with os.fdopen(fd, 'wb') as output, urllib.request.urlopen(asset['url'], timeout=60) as response:
            while chunk := response.read(1024 * 1024):
                size += len(chunk)
                if size > 100 * 1024 * 1024:
                    raise SetupError('Unexpected asset size: ' + name)
                sha.update(chunk)
                output.write(chunk)
        if sha.hexdigest() != asset['sha256']:
            raise SetupError('Checksum mismatch: ' + name)
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
        return path
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def properties(path):
    return dict(line.split('=', 1) for line in Path(path).read_text().splitlines()
                if '=' in line and not line.startswith('#'))


def check_archives(indexer_zip, dashboard_zip):
    with ZipFile(indexer_zip) as archive:
        names = [name for name in archive.namelist() if name.endswith('plugin-descriptor.properties')]
        if len(names) != 1:
            raise SetupError('Unexpected Indexer archive layout')
        descriptor = dict(line.split('=', 1) for line in archive.read(names[0]).decode().splitlines()
                          if '=' in line and not line.startswith('#'))
    if (descriptor.get('name'), descriptor.get('version'), descriptor.get('opensearch.version')) != (
            'opensearch-anomaly-detection', '3.6.0.0', '3.6.0'):
        raise SetupError('Indexer plugin version mismatch')
    for dependency in ('opensearch-job-scheduler', 'opensearch-security'):
        installed = INDEXER / 'plugins' / dependency / 'plugin-descriptor.properties'
        if not installed.is_file() or properties(installed).get('opensearch.version') != '3.6.0':
            raise SetupError('Missing/incompatible dependency: ' + dependency)
    if not (INDEXER / 'modules/lang-painless').is_dir():
        raise SetupError('Missing lang-painless module')
    with ZipFile(dashboard_zip) as archive:
        manifests = [json.loads(archive.read(name)) for name in archive.namelist()
                     if name.endswith('/opensearch_dashboards.json')]
    plugin = next((p for p in manifests if p.get('id') == 'anomalyDetectionDashboards'), {})
    if (plugin.get('version'), plugin.get('opensearchDashboardsVersion')) != ('3.6.0.0', '3.6.0'):
        raise SetupError('Dashboard plugin version mismatch')
    available = set()
    for path in DASHBOARD.rglob('opensearch_dashboards.json'):
        available.add(json.loads(path.read_text())['id'])
    missing = set(plugin.get('requiredPlugins', [])) - available
    if missing:
        raise SetupError('Missing Dashboard dependencies: ' + ', '.join(sorted(missing)))


def patched_asset(data, patch):
    old, new = patch['old'].encode(), patch['new'].encode()
    if digest(data) == patch['sha256'] and data.count(old) == 1:
        return data.replace(old, new), True
    # Verify an already patched file against the original hash; no blind regex patching.
    if data.count(new) == 1 and digest(data.replace(new, old)) == patch['sha256']:
        return data, False
    raise SetupError('Unknown Dashboard bundle; agent URL patch refused')


def patch_dashboard(patch, check_only=False):
    import brotli
    path = DASHBOARD / patch['path']
    original = path.read_bytes()
    updated, changed = patched_asset(original, patch)
    variants = {path: updated}
    for suffix in ('.gz', '.br'):
        compressed = Path(str(path) + suffix)
        if compressed.is_file():
            data = compressed.read_bytes()
            decoded = gzip.decompress(data) if suffix == '.gz' else brotli.decompress(data)
            # A stale compressed variant must not hide the corrected bundle from browsers.
            patched_asset(decoded, patch)
            if decoded != updated:
                changed = True
                if not check_only:
                    variants[compressed] = (gzip.compress(updated, mtime=0)
                                            if suffix == '.gz' else brotli.compress(updated))
    if check_only:
        if changed:
            raise SetupError('RC2 agent download URL patch is missing or stale')
        return False
    if changed:
        STATE.mkdir(parents=True, exist_ok=True)
        for file, content in variants.items():
            backup = STATE / (file.name + '.before-agent-url-fix')
            if not backup.exists():
                atomic_write(backup, file.read_bytes())
            atomic_write(file, content, file.stat().st_mode & 0o777)
    return changed


def run(command, **kwargs):
    return subprocess.run(command, check=True, **kwargs)


def dashboard_plugin_permissions(check_only=False):
    # The bootstrap deliberately uses umask 077 for credentials. The public,
    # checksum-pinned plugin code must also be readable by the Dashboard service.
    plugin = DASHBOARD / 'plugins/anomalyDetectionDashboards'
    changed = False
    for path in [plugin, *plugin.rglob('*')]:
        if path.is_symlink():
            raise SetupError('Unexpected symlink in Anomaly Detection Dashboard plugin')
        mode = path.stat().st_mode & 0o777
        wanted = 0o755 if path.is_dir() else 0o644 | (mode & 0o111)
        if mode != wanted:
            if check_only:
                raise SetupError('Anomaly Detection Dashboard plugin permissions need repair')
            path.chmod(wanted)
            changed = True
    return changed


def load_importer():
    spec = importlib.util.spec_from_file_location('cyberlab_detection', SHARE / 'install-detector.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def wait_for(client, path):
    deadline = time.monotonic() + 180
    while True:
        try:
            return client.request('GET', path)
        except Exception:
            if time.monotonic() >= deadline:
                raise SetupError('Timed out waiting for Indexer: ' + path) from None
            time.sleep(3)


def prepare_detector(importer, client, config, check_only=False, schedule_retry=True):
    template = importer.render_template(SHARE / 'ssh-auth-volume/detector.json', config['target_host'])
    try:
        detector_id, created = importer.ensure_detector(client, template, check_only=check_only)
    except importer.DetectionError as exc:
        raise SetupError(str(exc)) from None
    pending = STATE / 'ssh-detector.pending'
    if detector_id:
        if not check_only:
            atomic_write(STATE / 'ssh-detector-id', (detector_id + '\n').encode())
            pending.unlink(missing_ok=True)
        print('SSH detector prepared; start_requested=false; created=' + str(created).lower())
        return
    if check_only:
        if not pending.is_file():
            raise SetupError('Empty source without a pending detector retry')
        run(['systemctl', 'is-enabled', '--quiet', 'wazuh5x-detector-prepare.timer'])
        run(['systemctl', 'is-active', '--quiet', 'wazuh5x-detector-prepare.timer'])
    else:
        atomic_write(pending, b'waiting_for_source_data\n')
        (STATE / 'ssh-detector-id').unlink(missing_ok=True)
        if schedule_retry:
            atomic_write(UNIT_DIR / 'wazuh5x-detector-prepare.service', DETECTOR_SERVICE.encode(), 0o644)
            atomic_write(UNIT_DIR / 'wazuh5x-detector-prepare.timer', DETECTOR_TIMER.encode(), 0o644)
            run(['systemctl', 'daemon-reload'])
            run(['systemctl', 'enable', '--now', 'wazuh5x-detector-prepare.timer'])
    print('SSH detector pending: source is empty; automatic retry enabled; start_requested=false')


def retry_detector():
    config = json.loads(CONFIG.read_text())
    if not config['enabled']:
        return
    importer = load_importer()
    client = importer.Client(importer.admin_password())
    prepare_detector(importer, client, config, schedule_retry=False)


def provision(check_only=False):
    config = json.loads(CONFIG.read_text())
    lock = json.loads((SHARE / 'assets.json').read_text())
    for package in ('wazuh-manager', 'wazuh-indexer', 'wazuh-dashboard'):
        version = subprocess.check_output(['dpkg-query', '-W', '-f=${Version}', package], text=True).strip()
        if version != lock['deb_version']:
            raise SetupError('Unsupported ' + package + ' package version')
    if json.loads((DASHBOARD / 'package.json').read_text())['version'] != lock['opensearch_version']:
        raise SetupError('Unsupported OpenSearch Dashboards version')
    importer = load_importer()
    client = importer.Client(importer.admin_password())
    if client.request('GET', '/')['version']['number'] != lock['opensearch_version']:
        raise SetupError('Unsupported OpenSearch version')
    if not check_only:
        # A complete, pinned Linux agent download is checked before modifying any service.
        download('wazuh-agent_5.0.0-rc2_amd64.deb', lock['assets']['wazuh-agent_5.0.0-rc2_amd64.deb'])
        if config['enabled']:
            backend = download('anomaly-detection.zip', lock['assets']['anomaly-detection.zip'])
            frontend = download('anomaly-dashboard.zip', lock['assets']['anomaly-dashboard.zip'])
            check_archives(backend, frontend)
            descriptor = INDEXER / 'plugins/opensearch-anomaly-detection/plugin-descriptor.properties'
            if descriptor.exists() and properties(descriptor).get('version') != lock['plugin_version']:
                raise SetupError('Existing Anomaly Detection plugin has a different version')
            if not descriptor.exists():
                env = dict(os.environ, OPENSEARCH_PATH_CONF='/etc/wazuh-indexer',
                           OPENSEARCH_JAVA_HOME=str(INDEXER / 'jdk'))
                # The plugin loader validates Java and all extended plugin dependencies too.
                run([str(INDEXER / 'bin/opensearch-plugin'), 'install', '--batch', 'file:' + str(backend)], env=env, umask=0o022)
                run(['systemctl', 'restart', 'wazuh-indexer'])
            wait_for(client, '/_plugins/_anomaly_detection/stats')
        patched = patch_dashboard(lock['dashboard_patch'])
        needs_frontend = False
        permissions_repaired = False
        manifest = DASHBOARD / 'plugins/anomalyDetectionDashboards/opensearch_dashboards.json'
        if config['enabled']:
            if manifest.exists():
                installed = json.loads(manifest.read_text())
                if (installed.get('version'), installed.get('opensearchDashboardsVersion')) != ('3.6.0.0', '3.6.0'):
                    raise SetupError('Existing Anomaly Detection Dashboard plugin has a different version')
                permissions_repaired = dashboard_plugin_permissions()
            else:
                needs_frontend = True
        if needs_frontend or patched or permissions_repaired:
            run(['systemctl', 'stop', 'wazuh-dashboard'])
            try:
                if needs_frontend:
                    run([str(DASHBOARD / 'bin/opensearch-dashboards-plugin'), 'install',
                         'file:' + str(frontend), '--allow-root'], cwd=DASHBOARD, umask=0o022)
                    dashboard_plugin_permissions()
            finally:
                run(['systemctl', 'start', 'wazuh-dashboard'])
        if config['enabled']:
            prepare_detector(importer, client, config)
        atomic_write(STATE / 'setup.complete', b'complete\n')
    else:
        patch_dashboard(lock['dashboard_patch'], check_only=True)
        agent = CACHE / 'wazuh-agent_5.0.0-rc2_amd64.deb'
        if not agent.is_file() or digest(agent.read_bytes()) != lock['assets'][agent.name]['sha256']:
            raise SetupError('Verified RC2 agent package cache is missing')
        if config['enabled']:
            plugins = client.request('GET', '/_cat/plugins?format=json')
            if not any(p.get('component') == 'opensearch-anomaly-detection' and
                       p.get('version') == lock['plugin_version'] for p in plugins):
                raise SetupError('Anomaly Detection is not loaded in Indexer')
            client.request('GET', '/_plugins/_anomaly_detection/stats')
            manifest = DASHBOARD / 'plugins/anomalyDetectionDashboards/opensearch_dashboards.json'
            installed = json.loads(manifest.read_text())
            if installed.get('version') != lock['plugin_version']:
                raise SetupError('Anomaly Detection Dashboard plugin is missing or incompatible')
            dashboard_plugin_permissions(check_only=True)
            prepare_detector(importer, client, config, check_only=True)
    print('WAZUH ML ready' if config['enabled'] else 'WAZUH RC2 agent download ready; ML disabled')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('setup', 'check', 'prepare'))
    args = parser.parse_args()
    try:
        if hasattr(os, 'geteuid') and os.geteuid() != 0:
            raise SetupError('Run as root inside the Wazuh VM')
        if args.command == 'prepare':
            retry_detector()
        else:
            provision(check_only=args.command == 'check')
    except Exception as exc:
        # Never log credentials, authorization headers or API response bodies.
        text = str(exc) if isinstance(exc, SetupError) else type(exc).__name__
        print('WAZUH ML failed: ' + text, file=sys.stderr)
        sys.exit(1)

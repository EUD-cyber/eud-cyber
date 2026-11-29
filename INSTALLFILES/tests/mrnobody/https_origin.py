"""Real TLS nginx -> real Flask boundary/P06 route; target launch is a test double."""
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'TESTFILES/ATTACKER-V2'
sys.path.insert(0, str(BASE / 'web'))
import app as web
from deployment_config import DeploymentConfig
from lab_mode import nginx_content
from werkzeug.serving import make_server

NGINX = shutil.which('nginx')
SITE = (BASE / 'nginx/nordic-incident.conf').read_text()


def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


@unittest.skipUnless(NGINX and shutil.which('openssl'), 'Requires nginx and openssl')
class ExternalOrigin(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.config = DeploymentConfig('agent', 'http://master.test', 'loaded', True, True)
        self.launch = Mock(return_value=Mock(pid=1234))
        self.attrs = patch.multiple(web, DEPLOYMENT_CONFIG=self.config, BASE_DIR=self.root,
            SCRIPT_DIR=BASE/'scripts', PHASE_RUNNER=BASE/'scripts/run-phase.sh',
            STATE_DIR=self.root/'state', LOG_DIR=self.root/'logs',
            CAMPAIGN_LOG=self.root/'logs/campaign.log', launch=self.launch, campaign_process=None)
        self.attrs.start()
        self.addCleanup(self.attrs.stop)
        self.identity = patch('agent_client.load_agent_config', return_value=object())
        self.identity.start()
        self.addCleanup(self.identity.stop)
        self.backend = make_server('127.0.0.1', 0, web.app, threaded=True)
        threading.Thread(target=self.backend.serve_forever, daemon=True).start()
        self.addCleanup(self.backend.server_close)
        self.addCleanup(self.backend.shutdown)
        self.port = free_port()
        subprocess.run(['openssl', 'req', '-x509', '-nodes', '-newkey', 'rsa:2048', '-days', '1',
            '-subj', '/CN=localhost', '-keyout', str(self.root/'incident.key'),
            '-out', str(self.root/'incident.crt')], check=True, capture_output=True)

    def start_nginx(self, old=False):
        site = nginx_content(SITE, self.config)
        if old:
            start = site.index('    location / {', site.index('# HTTPS'))
            end = site.index('    location = /api/health', start)
            site = site[:start] + site[start:end].replace('$http_host;', '$host;') + site[end:]
        site = re.sub(r'listen (?:\[::\]:)?80 default_server;', 'listen 127.0.0.1:' + str(free_port()) + ';', site)
        site = re.sub(r'listen (?:\[::\]:)?443 ssl default_server;', 'listen 127.0.0.1:' + str(self.port) + ' ssl;', site)
        # Duplicate IPv4/IPv6 test listeners become one isolated listener.
        site = re.sub(r'(listen 127\.0\.0\.1:[0-9]+(?: ssl)?;)\s*\1', r'\1', site)
        site = site.replace('127.0.0.1:8082', '127.0.0.1:' + str(self.backend.server_port))
        site = site.replace('/etc/nordic-incident/tls/', str(self.root) + '/').replace('/var/log/nginx/', str(self.root) + '/')
        (self.root/'site.conf').write_text(site)
        config = self.root/'nginx.conf'
        config.write_text('pid ' + str(self.root/'nginx.pid') + ';\nerror_log ' + str(self.root/'error.log') + ';\n'
            'events {}\nhttp { access_log ' + str(self.root/'access.log') + ';\n'
            + ''.join(kind + '_temp_path ' + str(self.root/kind) + ';\n' for kind in ('client_body', 'proxy', 'fastcgi', 'uwsgi', 'scgi'))
            + 'include ' + str(self.root/'site.conf') + '; }\n')
        checked = subprocess.run([NGINX, '-t', '-c', str(config)], capture_output=True)
        self.assertEqual(checked.returncode, 0, checked.stderr.decode())
        self.nginx = subprocess.Popen([NGINX, '-c', str(config), '-g', 'daemon off;'],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        self.addCleanup(self.stop_nginx)
        for _ in range(100):
            if self.nginx.poll() is not None:
                self.fail(self.nginx.stderr.read().decode())
            try:
                with socket.create_connection(('127.0.0.1', self.port), timeout=.1):
                    return
            except OSError:
                time.sleep(.02)
        self.fail('nginx did not listen')

    def stop_nginx(self):
        if self.nginx.poll() is None:
            self.nginx.terminate()
            self.nginx.communicate(timeout=5)

    def request(self, path, host, method='GET', headers=None, body=None):
        connection = http.client.HTTPSConnection('127.0.0.1', self.port,
            context=ssl._create_unverified_context(), timeout=5)  # Disposable test certificate only.
        try:
            connection.request(method, path, body=body, headers={'Host': host, **(headers or {})})
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), json.loads(response.read())
        finally:
            connection.close()

    def submit(self, host, origin=None, csrf=True):
        status, headers, state = self.request('/api/master/admin/session', host)
        self.assertEqual(status, 200, state)
        request_headers = {'Cookie': headers['Set-Cookie'].split(';', 1)[0],
            'Origin': origin or 'https://' + host, 'Content-Type': 'application/json',
            'Sec-Fetch-Site': 'same-origin'}
        if csrf:
            request_headers['X-CSRF-Token'] = state['csrf']
        body = json.dumps(dict(target='10.0.0.5', protocol='ssh', username='student',
            password='fixture-only', live_lab=True, dry_run=True))
        return self.request('/api/phase/06/run', host, 'POST', request_headers, body)

    def test_old_host_drops_external_port_and_reproduces_origin_rejection(self):
        self.start_nginx(old=True)
        status, _, body = self.submit('slave.example.test:3003')
        self.assertEqual(status, 403, body)
        self.assertEqual(body['message'], 'Origin rejected.')
        self.launch.assert_not_called()

    def test_external_ip_dns_ports_work_but_wrong_origin_and_missing_csrf_fail(self):
        self.start_nginx()
        for host in ('10.134.71.145:3003', 'slave.example.test:18443'):
            status, _, body = self.submit(host)
            self.assertEqual(status, 200, body)
            self.assertTrue(body['dry_run'])
            self.assertIn('--dry-run', self.launch.call_args.args[1])
            self.assertEqual(self.launch.call_args.kwargs['env']['MRNOBODY_P06_LIVE_LAB'], '1')
        self.launch.reset_mock()
        for origin in ('https://evil.example:18443', 'https://slave.example.test', 'http://slave.example.test:18443'):
            status, _, body = self.submit('slave.example.test:18443', origin)
            self.assertEqual(status, 403, body)
        status, _, body = self.submit('slave.example.test:18443', csrf=False)
        self.assertEqual(status, 403, body)
        self.assertIn('CSRF', body['message'])
        self.launch.assert_not_called()


if __name__ == '__main__':
    unittest.main()

"""Disposable Docker mount/proxy tests; never use a lab VM or capture container."""
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.request
import urllib.error
import uuid
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'GUACVM/topology-api'))
from flask import Flask
from werkzeug.serving import make_server
import capture_api
import capture_files


@unittest.skipUnless(sys.platform=='linux' and os.environ.get('CYBERLAB_CAPTURE_DOCKER_TEST')=='1','Explicit disposable Docker test')
class RuntimeTests(unittest.TestCase):
    def test_persistent_nested_mount_with_read_only_uploads_and_writable_saves(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);content=root/'content';content.mkdir(mode=0o755)
            (content/'saved').mkdir(mode=0o755)
            saved=root/'saved';saved.mkdir(mode=0o755);os.chown(saved,1000,1000)
            (content/'uploaded.pcap').write_text('uploaded');(content/'uploaded.pcap').chmod(0o644)
            command=['docker','run','--rm','--user','1000:1000','-v',str(content)+':/captures:ro','-v',str(saved)+':/captures/saved','alpine:3.22','sh','-ec']
            subprocess.run(command+['test "$(cat /captures/uploaded.pcap)" = uploaded; ! touch /captures/forbidden; echo saved > /captures/saved/lesson.pcapng'],check=True,capture_output=True)
            self.assertEqual((saved/'lesson.pcapng').read_text(),'saved\n')
            subprocess.run(command+['test "$(cat /captures/saved/lesson.pcapng)" = saved; test "$(cat /captures/uploaded.pcap)" = uploaded'],check=True)
            self.assertFalse((content/'forbidden').exists())

    def test_real_nginx_accepts_upload_above_general_api_limit_and_proxies_download_delete(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);manifest=root/'enabled.json';manifest.write_text('{"enabled":true}')
            with patch.object(capture_api,'MANIFEST',manifest),patch.object(capture_files,'ROOT',root/'files'):
                app=Flask(__name__);app.register_blueprint(capture_api.api)
                backend=make_server('127.0.0.1',0,app,threaded=True)
                worker=threading.Thread(target=backend.serve_forever,daemon=True);worker.start()
                with socket.socket() as sock:
                    sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
                snippet=(ROOT/'GUACVM/capture/nginx-files.conf').read_text().replace('http://topology-api:5000','http://127.0.0.1:'+str(backend.server_port))
                cfg=root/'nginx.conf'
                cfg.write_text('events {}\nhttp { server { listen 127.0.0.1:'+str(port)+';\n'+snippet+'\n} }\n')
                name='capture-test-'+uuid.uuid4().hex[:10]
                try:
                    subprocess.run(['docker','run','-d','--name',name,'--network','host','-v',str(cfg)+':/etc/nginx/nginx.conf:ro','nginx:alpine'],check=True,capture_output=True)
                    base='http://127.0.0.1:'+str(port)+'/api/capture/files'
                    def request(method,url,data=None):
                        req=urllib.request.Request(url,data=data,method=method,headers={'Content-Type':'application/octet-stream' if method=='POST' else 'application/json'})
                        return urllib.request.urlopen(req,timeout=10)
                    for _ in range(60):
                        try:
                            with request('GET',base) as response:response.read()
                            break
                        except (OSError,urllib.error.URLError):time.sleep(.2)
                    payload=bytes.fromhex('d4c3b2a1')+struct.pack('<HHiIII',2,4,0,0,65535,1)+struct.pack('<IIII',0,0,60000,60000)+bytes(60000)
                    with request('POST',base+'?name=large.pcap',payload) as response:
                        self.assertEqual(response.status,201);identifier=json.load(response)['id']
                    with request('GET',base+'/'+identifier) as response:self.assertEqual(response.read(),payload)
                    with request('DELETE',base+'/'+identifier,b'{}') as response:self.assertTrue(json.load(response)['deleted'])
                    with request('GET',base) as response:self.assertEqual(json.load(response)['files'],[])
                finally:
                    subprocess.run(['docker','rm','-f',name],capture_output=True,check=False)
                    backend.shutdown();worker.join(timeout=5)


if __name__=='__main__':unittest.main()

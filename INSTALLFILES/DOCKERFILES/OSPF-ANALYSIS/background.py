"""Benign lab HTTP/HTTPS, DNS and TCP echo traffic. No external connections."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import socketserver
import ssl
import struct
import subprocess
import threading
import time


class Web(BaseHTTPRequestHandler):
    def do_GET(self):
        content=json.dumps({'service':'CyberLab training intranet','path':self.path,
                            'status':'ok','items':['orders','help','inventory'],
                            'training_text':'synthetic normal traffic '*40}).encode()
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(content)))
        self.end_headers();self.wfile.write(content)
    def log_message(self,*args):pass


class DNS(socketserver.BaseRequestHandler):
    def handle(self):
        data,sock=self.request
        if len(data)<17:return
        # Echo one normal question and answer A=10.210.10.100, TTL 60.
        response=data[:2]+b'\x81\x80'+b'\x00\x01\x00\x01\x00\x00\x00\x00'+data[12:]
        response+=b'\xc0\x0c\x00\x01\x00\x01'+struct.pack('!I',60)+b'\x00\x04\x0a\xd2\x0a\x64'
        sock.sendto(response,self.client_address)


class Echo(socketserver.BaseRequestHandler):
    def handle(self):
        data=self.request.recv(4096)
        self.request.sendall(b'TRAINING-ECHO '+data)


if __name__=='__main__':
    subprocess.run(['ip','route','replace','10.210.0.0/24','via','10.210.10.1'],check=True)
    subprocess.run(['ip','route','replace','10.210.20.0/24','via','10.210.10.1'],check=True)
    private=Path('/tmp/ospf-background');private.mkdir(mode=0o700,exist_ok=True)
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
                    '-keyout',str(private/'server.key'),'-out',str(private/'server.crt'),
                    '-subj','/CN=training-web.lab','-addext','subjectAltName=DNS:training-web.lab'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    http=ThreadingHTTPServer(('0.0.0.0',80),Web)
    https=ThreadingHTTPServer(('0.0.0.0',443),Web)
    context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(private/'server.crt',private/'server.key')
    https.socket=context.wrap_socket(https.socket,server_side=True)
    udp=socketserver.ThreadingUDPServer(('0.0.0.0',53),DNS)
    tcp=socketserver.ThreadingTCPServer(('0.0.0.0',9000),Echo)
    for service in (http,https,udp,tcp):threading.Thread(target=service.serve_forever,daemon=True).start()
    while True:time.sleep(10)

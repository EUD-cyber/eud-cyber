"""Read-only teaching HMI: fixed Modbus targets, independent availability logs."""
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import threading
import time
from urllib.parse import urlparse
from client import exchange


def emit(event,**fields):
    print(json.dumps(dict(timestamp=datetime.now(timezone.utc).isoformat(),event=event,**fields)),flush=True)


class Monitor:
    def __init__(self,model,host,port,read=exchange,now=time.time):
        self.model=model;self.host=host;self.port=port;self.read=read;self.now=now
        self.lock=threading.Lock();self.data=None;self.last_read=None;self.changed=None
        self.status='connecting';self.last_log=0

    def sample(self):
        now=self.now()
        try:
            data=self.read(self.host,self.port)
            if data['model']!=(1 if self.model=='water-tank' else 2):raise ValueError('Wrong process model')
            with self.lock:
                previous=self.data
                if previous is None or previous['tick']!=data['tick']:self.changed=now
                status='stale' if now-self.changed>=5 else 'stopped' if not data['enabled'] else 'running'
                if previous:
                    changes={k:dict(previous=previous[k],value=data[k]) for k in ('target','enabled','automatic','disturbance','alarm') if previous[k]!=data[k]}
                    if changes:emit('process_change',model=self.model,changes=changes)
                self.data=data;self.last_read=now
        except (OSError,ValueError,RuntimeError,KeyError):status='offline'
        with self.lock:
            if status!=self.status:
                emit('process_status',model=self.model,previous=self.status,status=status)
            if now-self.last_log>=30:
                emit('observer_heartbeat',model=self.model,status=status,lastRead=self.last_read)
                self.last_log=now
            self.status=status

    def snapshot(self):
        with self.lock:
            # Last observations are labelled; never invent fresh values while offline.
            age=None if self.last_read is None else round(max(0,self.now()-self.last_read),1)
            status='stale' if self.status in ('running','stopped') and age is not None and age>=8 else self.status
            return dict(model=self.model,status=status,data=self.data,lastRead=self.last_read,
                        ageSeconds=age,
                        target=dict(host=self.host,port=self.port))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        route=urlparse(self.path)
        if route.path=='/api/state':
            body=json.dumps({key:value.snapshot() for key,value in self.server.monitors.items()}).encode();mime='application/json'
        elif route.path in ('/','/hmi.js','/hmi.css'):
            name='hmi.html' if route.path=='/' else route.path[1:]
            body=Path(__file__).with_name(name).read_bytes()
            mime='text/html' if name.endswith('.html') else 'text/javascript' if name.endswith('.js') else 'text/css'
        else:self.send_error(404);return
        self.send_response(200);self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'self'")
        self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)

    def log_message(self,*args):pass


def main():
    host=os.environ.get('OT_HOST','192.168.3.20')
    monitors={model:Monitor(model,host,int(os.environ.get(key,port))) for model,key,port in
              [('water-tank','WATER_PORT','502'),('cooling','COOLING_PORT','1502')]}
    for monitor in monitors.values():
        def watch(monitor=monitor):
            while True:monitor.sample();time.sleep(1)
        threading.Thread(target=watch,daemon=True).start()
    with ThreadingHTTPServer(('0.0.0.0',8080),Handler) as server:
        server.monitors=monitors;emit('observer_started',host=host,port=8080);server.serve_forever()


if __name__=='__main__':main()

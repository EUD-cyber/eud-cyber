"""Portal capture API. No SSH keys, Docker socket or root privileges in this layer."""
import json
import http.client
from pathlib import Path
from flask import Blueprint,jsonify,request
import nat_client

api=Blueprint('packet_capture',__name__)
MANIFEST=Path('/data/capture-installation.json')


def enabled():
    try: return json.loads(MANIFEST.read_text()).get('enabled') is True
    except (OSError,ValueError): return False


@api.get('/api/capture')
def feature():
    return jsonify(enabled=enabled(),interface='mirror0' if enabled() else None)


def call(action,body):
    if not enabled(): return jsonify(error='Capture is not installed',enabled=False),404
    client=nat_client.UnixConnection('localhost',timeout=25)
    try:
        client.request('POST','/capture/'+action,json.dumps(body),{'Content-Type':'application/json'})
        response=client.getresponse();data=json.loads(response.read(65537))
        return jsonify(data),response.status
    except (OSError,ValueError,http.client.HTTPException): return jsonify(error='Local capture helper unavailable'),503
    finally: client.close()


@api.before_request
def same_origin():
    if request.method=='POST':
        origin=request.headers.get('Origin')
        if origin and origin!=request.host_url.rstrip('/'):
            return jsonify(error='Cross-origin changes are forbidden'),403
        if not request.is_json: return jsonify(error='Expected application/json'),415


@api.get('/api/capture/ports')
def ports(): return call('ports',{})


@api.get('/api/capture/status')
def status(): return call('status',{})


@api.post('/api/capture/start')
def start(): return call('start',request.get_json())


@api.post('/api/capture/stop')
def stop(): return call('stop',request.get_json())

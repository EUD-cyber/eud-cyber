"""Portal capture API. No SSH keys, Docker socket or root privileges in this layer."""
import json
import http.client
from pathlib import Path
from flask import Blueprint,jsonify,request,send_file
import nat_client
import capture_files
from werkzeug.exceptions import RequestEntityTooLarge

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
    client=nat_client.UnixConnection('localhost',timeout=50 if action=='restart-viewer' else 25)
    try:
        client.request('POST','/capture/'+action,json.dumps(body),{'Content-Type':'application/json'})
        response=client.getresponse();data=json.loads(response.read(65537))
        return jsonify(data),response.status
    except (OSError,ValueError,http.client.HTTPException): return jsonify(error='Local capture helper unavailable'),503
    finally: client.close()


@api.before_request
def same_origin():
    if request.method in ('POST','DELETE'):
        origin=request.headers.get('Origin')
        if origin and origin!=request.host_url.rstrip('/'):
            return jsonify(error='Cross-origin changes are forbidden'),403
        if request.endpoint=='packet_capture.upload_file':
            if request.mimetype!='application/octet-stream':return jsonify(error='Expected application/octet-stream'),415
        elif not request.is_json: return jsonify(error='Expected application/json'),415
    if request.path.startswith('/api/capture/files') and not enabled():
        return jsonify(error='Capture is not installed',enabled=False),404


@api.get('/api/capture/ports')
def ports(): return call('ports',{})


@api.get('/api/capture/status')
def status(): return call('status',{})


@api.post('/api/capture/start')
def start(): return call('start',request.get_json())


@api.post('/api/capture/stop')
def stop(): return call('stop',request.get_json())


@api.post('/api/capture/restart-viewer')
def restart_viewer(): return call('restart-viewer',request.get_json())


@api.errorhandler(capture_files.FileError)
def file_error(error):return jsonify(error=error.message),error.status


@api.errorhandler(RequestEntityTooLarge)
def too_large(error):return jsonify(error='Filen må højst være 100 MiB.'),413


@api.errorhandler(OSError)
def storage_error(error):return jsonify(error='Kunne ikke læse eller skrive fillageret. Prøv at opdatere listen.'),503


@api.get('/api/capture/files')
def files():return jsonify(capture_files.listing())


@api.post('/api/capture/files')
def upload_file():
    request.max_content_length=capture_files.MAX_FILE
    return jsonify(capture_files.upload(request.args.get('name',''),request.stream,request.content_length)),201


@api.get('/api/capture/files/<identifier>')
def download_file(identifier):
    path,name=capture_files.download(identifier)
    response=send_file(path,as_attachment=True,download_name=name,mimetype='application/octet-stream',max_age=0)
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Cache-Control']='no-store'
    return response


@api.delete('/api/capture/files/<identifier>')
def delete_file(identifier):
    capture_files.delete(identifier)
    return jsonify(deleted=True)

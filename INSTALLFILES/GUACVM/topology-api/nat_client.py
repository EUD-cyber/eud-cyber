"""Unprivileged client and durable PostgreSQL-to-host NAT reconciliation."""
import http.client
import json
import os
import socket
import threading
import time


class NatError(Exception):
    pass


class UnixConnection(http.client.HTTPConnection):
    def connect(self):
        self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        self.sock.settimeout(20)
        self.sock.connect(os.environ['GUACVM_NAT_SOCKET'])


def call(action,rules):
    if not os.environ.get('GUACVM_NAT_SOCKET'):
        raise NatError('Host NAT helper is not configured; update the GUACVM host service first')
    client=UnixConnection('localhost',timeout=20)
    try:
        client.request('POST','/'+action,json.dumps(dict(rules=rules)),{'Content-Type':'application/json'})
        response=client.getresponse()
        data=json.loads(response.read(65537))
        if response.status!=200:
            raise NatError(data.get('error','NAT helper rejected the change'))
        return data['rules']
    except (OSError,ValueError,http.client.HTTPException):
        raise NatError('Host NAT helper is unavailable; check guac-nat-api.service') from None
    finally:
        client.close()


def web_config(metadata):
    if metadata['protocol'] not in ('http','https'):
        return None
    if 'externalPort' in metadata:
        return dict(key=metadata['natKey'],externalPort=metadata['externalPort'],host=metadata['host'],port=metadata['port'])
    legacy=metadata.get('legacy',{})
    baseline={3001:('baseline-wazuh','172.20.0.20'),3002:('baseline-opnsense','172.20.0.2')}
    if 'url' not in legacy and legacy.get('port') in baseline:
        key,host=baseline[legacy['port']]
        return dict(key=key,externalPort=legacy['port'],host=host,port=443)
    return None


def desired(db,lab):
    result=[]
    for row in db.execute('SELECT key,metadata,removed FROM cyberlab_connection WHERE lab=%s ORDER BY key',(lab,)).fetchall():
        rule=web_config(row['metadata'])
        if rule and not row['removed']:
            result.append(rule)
    return result


def status(db,lab):
    row=db.execute('SELECT revision,applied_revision,error FROM cyberlab_nat_status WHERE lab=%s',(lab,)).fetchone()
    return dict(state='active' if row['revision']==row['applied_revision'] else 'pending',**row)


def reconcile(database,initialize,lab):
    with database() as db:
        initialize(db)
        state=status(db,lab)
        if state['state']=='active':
            return
        try:
            call('apply',desired(db,lab))
        except NatError as error:
            db.execute('UPDATE cyberlab_nat_status SET error=%s WHERE lab=%s',(str(error),lab))
        else:
            db.execute("UPDATE cyberlab_nat_status SET applied_revision=revision,error='' WHERE lab=%s",(lab,))


def start(database,initialize,lab_id):
    if not os.environ.get('GUACVM_NAT_SOCKET'):
        return
    def worker():
        while True:
            try: reconcile(database,initialize,lab_id())
            except Exception: pass  # DB restore/startup is transient; durable revision remains pending.
            time.sleep(2)
    threading.Thread(target=worker,daemon=True,name='nat-reconcile').start()

"""Idempotently materialize selected VM recipes using the same connection API.

Ownership/fingerprints commit in the API transaction. Manual edits/removals take
ownership, so a later startup or changed install plan cannot overwrite them.
"""
import fcntl
import hashlib
import hmac
import json
import os
from pathlib import Path
import threading
import time

from install_catalog import connections


def reconcile(app,plan):
    import connections as service
    recipes=connections(plan)
    if plan['lab']!=service.lab_id(): raise ValueError('Manifest belongs to another lab')
    lock=Path(os.environ.get('GUACVM_INSTALL_LOCK','/data/installation.lock'))
    lock.parent.mkdir(parents=True,exist_ok=True)
    with lock.open('a') as f:
        try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: return dict(state='busy')
        with service.database() as db:
            service.initialize(db)
            rows={r['key']:r for r in db.execute('SELECT * FROM cyberlab_connection WHERE lab=%s',(plan['lab'],)).fetchall()}
        desired={r['key'] for r in recipes}
        result=dict(state='complete',lab=plan['lab'],selected=plan['components'],changed=0,manual=0,errors=[])
        with app.test_client() as client:
            for recipe in recipes:
                row=rows.get(recipe['key'])
                if row and row['metadata'].get('source')!='installer':
                    result['manual']+=1;continue
                fingerprint=hmac.new(service.signing_key(),json.dumps(recipe,sort_keys=True).encode(),hashlib.sha256).hexdigest()
                if row and not row['removed'] and row['metadata'].get('installFingerprint')==fingerprint: continue
                body=dict(recipe['body'])
                if row: body['version']=row['version']
                context=dict(component=recipe['component'],fingerprint=fingerprint,parameters=recipe['parameters'])
                operation='install-'+hashlib.sha256((recipe['key']+fingerprint+str(body.get('version',0))).encode()).hexdigest()
                response=client.put('/api/vm-connections/'+recipe['key'],json=body,
                    headers={'Idempotency-Key':operation},environ_overrides={'cyberlab.installer':context})
                if response.status_code in (200,202): result['changed']+=1
                else: result['errors'].append(dict(key=recipe['key'],error=response.get_json().get('error','Provisioning failed')))
            for key,row in rows.items():
                if key in desired or row['removed'] or row['metadata'].get('source')!='installer': continue
                operation='install-remove-'+hashlib.sha256((key+str(row['version'])).encode()).hexdigest()
                response=client.delete('/api/vm-connections/'+key,json={'version':row['version']},
                    headers={'Idempotency-Key':operation},environ_overrides={'cyberlab.installer':{'component':row['metadata']['component']}})
                if response.status_code in (200,202): result['changed']+=1
                else: result['errors'].append(dict(key=key,error=response.get_json().get('error','Removal failed')))
        if result['errors']: result['state']='pending'
        return result


def start(app):
    filename=os.environ.get('GUACVM_INSTALL_MANIFEST')
    if not filename: return
    def worker():
        while True:
            try:
                result=reconcile(app,json.loads(Path(filename).read_text(encoding='utf-8')))
                if result['state']=='pending': app.logger.warning('Selected VM provisioning pending: %s',len(result['errors']))
            except Exception as error:
                # Never log a manifest/body: recipes may carry connection passwords.
                app.logger.warning('Selected VM provisioning retry (%s)',type(error).__name__)
            time.sleep(5)
    threading.Thread(target=worker,daemon=True,name='installation-reconcile').start()

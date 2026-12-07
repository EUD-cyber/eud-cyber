"""Root-side capture broker, called only by the existing local NAT Unix helper."""
import json
from pathlib import Path
import subprocess
from datetime import datetime,timezone
import ipaddress

ROOT=Path('/opt/cyberlab-capture')
CONFIG=Path('/etc/cyberlab-capture.json')
INVENTORY=Path('/var/lib/cyberlab-capture/port-inventory.json')
PORTS=[f'Ethernet{n}' for n in range(0,80,4)]


def request(action,body):
    if not isinstance(body,dict) or action not in ('ports','status','start','stop','restart-viewer'):
        raise ValueError('Invalid capture operation')
    expected={'port','direction'} if action=='start' else set()
    if set(body)!=expected or (action=='start' and (body['port'] not in PORTS or body['direction'] not in ('rx','tx','both'))):
        raise ValueError('Select one allowlisted port and direction')
    if not CONFIG.exists(): raise ValueError('Capture is not installed for this lab')
    config=json.loads(CONFIG.read_text())
    if action=='restart-viewer':
        # A fixed local operation; no Docker socket or arbitrary target in the API.
        try:
            response=subprocess.run(['/usr/bin/python3',str(ROOT/'runtime.py'),'restart-viewer'],
                capture_output=True,text=True,timeout=40,check=True)
            result=json.loads(response.stdout)
            if result.get('restarted') is not True: raise ValueError('Unexpected restart result')
            return result
        except (OSError,ValueError,subprocess.SubprocessError):
            raise RuntimeError('Wireshark could not restart; check the GuacVM capture service') from None
    address=str(ipaddress.IPv4Address(config['switch_address']))
    if not address.startswith('172.20.0.') or config.get('version')!=1:
        raise ValueError('Invalid installed switch address')
    command=['ssh','-F','/dev/null','-T','-i',str(ROOT/'id_ed25519'),
        '-o','IdentitiesOnly=yes','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes',
        '-o','UserKnownHostsFile='+str(ROOT/'known_hosts'),'-o','ConnectTimeout=5',
        '-o','ServerAliveInterval=5','-o','ServerAliveCountMax=1','admin@'+address]
    try:
        response=subprocess.run(command,input=json.dumps(dict(action=action,**body)),
            capture_output=True,text=True,timeout=20)
        if not response.stdout or len(response.stdout)>65536:
            raise RuntimeError('Switch capture endpoint unavailable; check pinned SSH host key and OOBM')
        result=json.loads(response.stdout)
    except (OSError,ValueError,subprocess.SubprocessError):
        raise RuntimeError('Switch capture endpoint unavailable; check pinned SSH host key and OOBM') from None
    if not result.get('ok'):
        raise ValueError(result.get('error','Switch rejected the capture operation'))
    result=result['result']
    if action=='ports':
        result['switch']=dict(name=config['name'],address=address,lab=config['lab'])
        snapshot=json.loads(INVENTORY.read_text()) if INVENTORY.exists() else {}
        if snapshot.get('lab')!=config['lab']: snapshot={}
        peers=snapshot.get('ports',{})
        for port in result['ports']:
            port['connections']=peers.get(port['port'],[])
        when=snapshot.get('observed_at')
        try: stale=(datetime.now(timezone.utc)-datetime.fromisoformat(when)).total_seconds()>30
        except (ValueError,TypeError): stale=True
        result['connectionsObservedAt']=when
        result['connectionsStale']=stale
    return result

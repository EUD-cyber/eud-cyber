#!/usr/bin/env python3
"""Forced-command SSH endpoint for one lab's software mirror. JSON stdin only."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

CONFIG = Path('/etc/cyberlab-capture-switch.json')
STATE = Path('/var/lib/cyberlab/capture-session.json')
PREF = 49205
HANDLE = 0x4e05
DIRECTIONS = {'rx': ('ingress',), 'tx': ('egress',), 'both': ('ingress', 'egress')}
PORTS = [f'Ethernet{n}' for n in range(0,80,4)]


def run(*args):
    return subprocess.run(list(args),check=True,capture_output=True,text=True,timeout=10).stdout


def request(value):
    if not isinstance(value,dict) or value.get('action') not in ('ports','status','start','stop'):
        raise ValueError('Unknown capture operation')
    fields = {'action','port','direction'} if value['action']=='start' else {'action'}
    if set(value)!=fields:
        raise ValueError('Unexpected capture fields')
    if value['action']=='start' and (not isinstance(value['port'],str) or not isinstance(value['direction'],str)
                                   or value['port'] not in PORTS or value['direction'] not in DIRECTIONS):
        raise ValueError('Select a data port Ethernet0..76 and rx, tx or both')
    return value


def manifest():
    config=json.loads(CONFIG.read_text())
    if (config.get('version')!=1 or set(config.get('ports',{}))!=set(PORTS)
            or config.get('destination',{}).get('interface')!='eth21'):
        raise ValueError('Invalid installed switch capture mapping')
    for number,port in enumerate(PORTS,1):
        if config['ports'][port].get('interface')!=f'eth{number}':
            raise ValueError('Unsupported capture interface mapping')
    return config


def links():
    return {i['ifname']:i for i in json.loads(run('ip','-j','link'))}


def mapped(row, interfaces):
    return interfaces.get(row['interface'],{}).get('address','').lower()==row['mac'].lower()


def filters(interface,direction):
    return json.loads(run('tc','-s','-j','filter','show','dev',interface,direction))


def ours(rule):
    options=rule.get('options',{})
    handle=options.get('handle',0)
    if isinstance(handle,str):
        try: handle=int(handle,0)
        except ValueError: return False
    actions=options.get('actions',[])
    return (rule.get('kind')=='matchall' and rule.get('pref')==PREF and handle==HANDLE
            and len(actions)==1 and actions[0].get('kind')=='mirred'
            and actions[0].get('mirred_action')=='mirror'
            and actions[0].get('direction')=='egress' and actions[0].get('to_dev')=='eth21')


def owned_rules(interface,direction,allowed):
    candidates=[f for f in filters(interface,direction) if f.get('pref')==PREF and f.get('options')]
    if candidates and (not allowed or any(not ours(f) for f in candidates)):
        raise ValueError('Reserved capture filter was changed or is not owned; no filters removed')
    return candidates


def read_session():
    if not STATE.exists():
        return dict(version=1,enabled=False,port=None,direction=None,owned_ports=[],error='')
    state=json.loads(STATE.read_text())
    if state.get('version')!=1 or any(p not in PORTS for p in state.get('owned_ports',[])):
        raise ValueError('Invalid capture session journal')
    return state


def save(state):
    STATE.parent.mkdir(parents=True,exist_ok=True)
    fd,temp=tempfile.mkstemp(dir=STATE.parent,prefix='.mirror-')
    try:
        with os.fdopen(fd,'w') as stream: json.dump(state,stream)
        os.chmod(temp,0o600);os.replace(temp,STATE)
    finally:
        if os.path.exists(temp): os.unlink(temp)


def remove_rules(config,ports):
    # Validate the entire removal plan before deleting even one direction.
    planned=[]
    for port in ports:
        interface=config['ports'][port]['interface']
        for direction in ('ingress','egress'):
            if owned_rules(interface,direction,True): planned.append((interface,direction))
    for interface,direction in planned:
        run('tc','filter','del','dev',interface,direction,'protocol','all','pref',str(PREF),
            'handle',str(HANDLE),'matchall')


def add_rules(config,port,direction):
    interface=config['ports'][port]['interface']
    qdiscs=json.loads(run('tc','-j','qdisc','show','dev',interface))
    if not any(q.get('kind')=='clsact' for q in qdiscs):
        if any(q.get('kind')=='ingress' for q in qdiscs):
            raise ValueError('Existing ingress qdisc prevents capture; it is not replaced')
        run('tc','qdisc','add','dev',interface,'clsact')
    for d in DIRECTIONS[direction]:
        run('tc','filter','add','dev',interface,d,'protocol','all','pref',str(PREF),
            'handle',str(HANDLE),'matchall','skip_hw','action','mirred','egress','mirror','dev','eth21')


def status(config,state):
    actual=[];conflict=False;counts={}
    for port in state['owned_ports']:
        interface=config['ports'][port]['interface']
        for direction in ('ingress','egress'):
            try: rules=owned_rules(interface,direction,True)
            except ValueError: conflict=True;continue
            if rules:
                actual.append((port,direction))
                counts[direction]=rules[0].get('options',{}).get('actions',[{}])[0].get('stats',{})
    expected=[(state['port'],d) for d in DIRECTIONS.get(state.get('direction'),())] if state['enabled'] else []
    aligned=not conflict and sorted(actual)==sorted(expected)
    return dict(desired=dict(enabled=state['enabled'],port=state['port'],direction=state['direction']),
                state=('configured' if state['enabled'] else 'stopped') if aligned else 'degraded',
                rulesInstalled=bool(actual),rulesMatchDesired=aligned,counters=counts,
                packetDeliveryVerified=False,error=state.get('error',''))


def operate(value):
    value=request(value)
    config=manifest();state=read_session()
    if value['action']=='ports':
        data=json.loads(run('sonic-cfggen','-d','--print-data'));interfaces=links()
        if data.get('DEVICE_METADATA',{}).get('localhost',{}).get('hwsku')!='Force10-S6000':
            raise ValueError('Unsupported switch profile')
        result=[]
        for port in PORTS:
            row=data.get('PORT',{}).get(port,{})
            interface=config['ports'][port]['interface']
            membership=[]
            for key,member in data.get('VLAN_MEMBER',{}).items():
                vlan,_,nic=key.partition('|')
                if nic==port: membership.append(dict(vlan=vlan,tagging=member.get('tagging_mode')))
            result.append(dict(port=port,description=row.get('description',''),
                adminStatus=row.get('admin_status','unknown'),
                linkStatus=interfaces.get(interface,{}).get('operstate','UNKNOWN').lower(),
                vlans=membership,mappingValid=mapped(config['ports'][port],interfaces)))
        return dict(ports=result,session=status(config,state),destination='Ethernet80',engine='linux-tc')
    if value['action']=='status': return status(config,state)
    if value['action']=='start':
        interfaces=links()
        if not mapped(config['ports'][value['port']],interfaces) or not mapped(config['destination'],interfaces):
            raise ValueError('Source or MIRROR NIC MAC no longer matches the installed mapping')
        # Refuse a reserved preference installed without our journal; ordinary
        # unrelated tc rules are preserved, including on the same clsact qdisc.
        for direction in ('ingress','egress'):
            owned_rules(config['ports'][value['port']]['interface'],direction,value['port'] in state['owned_ports'])
        if (state['enabled'] and state['port']==value['port'] and state['direction']==value['direction']
                and status(config,state)['rulesMatchDesired']): return status(config,state)
    before=copy.deepcopy(state)
    ports=list(state['owned_ports'])
    if value['action']=='start' and value['port'] not in ports: ports.append(value['port'])
    state['owned_ports']=ports
    save(state)  # Durable cleanup plan for an interrupted operation.
    try:
        remove_rules(config,ports)
        if value['action']=='start': add_rules(config,value['port'],value['direction'])
        state.update(enabled=value['action']=='start',port=value.get('port'),direction=value.get('direction'),
                     owned_ports=[value['port']] if value['action']=='start' else [],error='')
        save(state)
    except Exception:
        # Restore the previous session when possible, without deleting another
        # user's qdisc or modified filter. Retain the cleanup journal on failure.
        try:
            remove_rules(config,ports)
            if before['enabled']: add_rules(config,before['port'],before['direction'])
            save(before)
        except Exception:
            state['error']='Capture operation and rollback failed; inspect owned rules before retry'
            save(state)
        raise
    return status(config,state)


def main():
    if os.geteuid()!=0: raise ValueError('The forced command must run through the installed sudo rule')
    data=sys.stdin.buffer.read(8193)
    if len(data)>8192: raise ValueError('Capture request too large')
    import fcntl
    with open('/run/lock/cyberlab-capture-control.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        return operate(json.loads(data))


if __name__=='__main__':
    try: print(json.dumps(dict(ok=True,result=main())))
    except (ValueError,OSError,KeyError,subprocess.SubprocessError) as error:
        print(json.dumps(dict(ok=False,error=str(error)[:500])))
        sys.exit(1)

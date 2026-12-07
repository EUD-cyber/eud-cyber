#!/usr/bin/env python3
"""Privileged host helper: fixed TCP NAT operations over a local Unix socket.

No Docker socket, shell command, arbitrary path or arbitrary iptables input is
accepted from callers. nat.sh and the API share this persistent rule model.
"""
from __future__ import annotations

import contextlib
import fcntl
import http.server
import ipaddress
import json
import os
from pathlib import Path
import re
import shlex
import socket
import socketserver
import subprocess
import sys
import tempfile
import importlib.util

STATE = Path(os.environ.get('CYBERLAB_NAT_STATE','/var/lib/cyberlab-nat/rules.json'))
SOCKET = os.environ.get('CYBERLAB_NAT_SOCKET','/run/cyberlab-nat/manager.sock')
LOCK = Path(SOCKET).with_name('manager.lock')
EXTERNAL_IF, LAB_IF, SOURCE_IP = 'eth0', 'eth1', '172.20.0.1'
CHAINS = {'nat':('CYBERLAB_DNAT','CYBERLAB_SNAT'), 'filter':('CYBERLAB_FORWARD',)}
LEGACY_DEFAULTS = [dict(key='baseline-wazuh',externalPort=3001,host='172.20.0.20',port=443),
            dict(key='baseline-opnsense',externalPort=3002,host='172.20.0.2',port=443)]
DEFAULTS = []
RESERVED_PORTS = {2375,2376,5432,8080,9443}


class Invalid(ValueError):
    pass


def run(args, text=None):
    result = subprocess.run(args,input=text,text=True,capture_output=True,timeout=15,check=False)
    if result.returncode:
        raise RuntimeError('Host network command failed: '+args[0])
    return result.stdout


@contextlib.contextmanager
def locked():
    LOCK.parent.mkdir(parents=True,exist_ok=True,mode=0o750)
    with LOCK.open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        yield


def external_ip():
    result = json.loads(run(['ip','-j','-4','addr','show','dev',EXTERNAL_IF]))
    for iface in result:
        for a in iface.get('addr_info',[]):
            if a.get('scope')=='global':
                return str(ipaddress.IPv4Address(a['local']))
    raise Invalid('GUACVM external IPv4 address is unavailable')


def target_ip(host):
    if not isinstance(host,str) or len(host)>253 or not re.fullmatch(r'[A-Za-z0-9.-]+',host):
        raise Invalid('NAT host must be an IPv4 address or DNS hostname')
    try:
        ip = ipaddress.IPv4Address(host)
    except ValueError:
        try:
            answers = {a[4][0] for a in socket.getaddrinfo(host,None,socket.AF_INET,socket.SOCK_STREAM)}
        except OSError:
            raise Invalid('NAT host could not be resolved') from None
        if len(answers)!=1:
            raise Invalid('NAT hostname must resolve to exactly one IPv4 address')
        ip = ipaddress.IPv4Address(answers.pop())
    if ip.is_loopback or ip.is_multicast or ip.is_unspecified or ip.is_link_local or str(ip)==SOURCE_IP:
        raise Invalid('Invalid NAT destination address')
    route = json.loads(run(['ip','-j','-4','route','get',str(ip)]))
    if not route or route[0].get('dev')!=LAB_IF or route[0].get('type') in ('local','broadcast','unreachable','blackhole'):
        raise Invalid('NAT destination must be reachable through the lab interface eth1')
    return str(ip)


def port_matches(value, port):
    for item in value.split(','):
        pair=item.split(':')
        if all(p.isdigit() for p in pair) and len(pair) in (1,2):
            if int(pair[0])<=port<=int(pair[-1]):
                return True
    return False


def foreign_port_conflict(saved, port):
    for line in saved.splitlines():
        if not line.startswith('-A '):
            continue
        tokens=shlex.split(line)
        if tokens[1] in CHAINS['nat'] or tokens[1] in CHAINS['filter']:
            continue
        if '-j' not in tokens or tokens[tokens.index('-j')+1] not in ('DNAT','REDIRECT'):
            continue
        if '-p' in tokens and tokens[tokens.index('-p')+1] not in ('tcp','6','all'):
            continue
        for flag in ('--dport','--destination-port','--dports','--destination-ports'):
            if flag in tokens and (tokens[tokens.index(flag)-1]=='!' or port_matches(tokens[tokens.index(flag)+1],port)):
                return True
        # A foreign DNAT without a destination-port match claims every TCP port.
        if not any(flag in tokens for flag in ('--dport','--destination-port','--dports','--destination-ports')):
            return True
    return False


def occupied_nat_ports(saved):
    # Allocation also excludes live rules in our own chain: a deletion may be
    # committed in PostgreSQL while its old forwarding rule still awaits apply.
    ports=set()
    flags=('--dport','--destination-port','--dports','--destination-ports')
    for line in saved.splitlines():
        if not line.startswith('-A '): continue
        tokens=shlex.split(line)
        if '-j' not in tokens or tokens[tokens.index('-j')+1] not in ('DNAT','REDIRECT'): continue
        if '-p' in tokens and tokens[tokens.index('-p')+1] not in ('tcp','6','all'): continue
        matches=[flag for flag in flags if flag in tokens]
        if not matches or any(tokens[tokens.index(flag)-1]=='!' for flag in matches):
            return set(range(1024,65536))
        for flag in matches:
            for item in tokens[tokens.index(flag)+1].split(','):
                pair=item.split(':')
                if len(pair) in (1,2) and all(p.isdigit() for p in pair):
                    ports.update(range(max(1024,int(pair[0])),min(65535,int(pair[-1]))+1))
    return ports


def validate(rules, allocate=False):
    if not isinstance(rules,list) or len(rules)>256:
        raise Invalid('Expected at most 256 NAT rules')
    saved = run(['iptables-save','-t','nat'])
    listeners = run(['ss','-H','-ltn'])
    listening_ports = set()
    for line in listeners.splitlines():
        fields=line.split()
        if len(fields)>=4:
            part=fields[3].rsplit(':',1)[-1]
            if part.isdigit():
                listening_ports.add(int(part))
    occupied = set()
    if allocate:
        occupied = occupied_nat_ports(saved) | listening_ports | RESERVED_PORTS
        occupied.update(r['externalPort'] for r in rules if isinstance(r,dict) and type(r.get('externalPort')) is int)
    keys,ports=set(),set()
    result=[]
    for rule in rules:
        if not isinstance(rule,dict) or set(rule)!={'key','externalPort','host','port'}:
            raise Invalid('Invalid NAT rule fields')
        if not isinstance(rule['key'],str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}',rule['key']):
            raise Invalid('Invalid NAT key')
        port=rule['externalPort']
        if allocate and port is None:
            port=next((p for p in range(3000,65536) if p not in occupied),None)
            if port is None: raise Invalid('No free external TCP port is available in 3000..65535')
            occupied.add(port)
            rule=dict(rule,externalPort=port)
        if type(port) is not int or not 1024<=port<=65535 or port in RESERVED_PORTS:
            raise Invalid('External port must be 1024..65535 and not a reserved management port')
        if type(rule['port']) is not int or not 1<=rule['port']<=65535:
            raise Invalid('Invalid destination port')
        if rule['key'] in keys or port in ports:
            raise Invalid('Duplicate NAT key or external port')
        if port in listening_ports or foreign_port_conflict(saved,port):
            raise Invalid(f'External port {port} is already used by a listener or another NAT rule')
        keys.add(rule['key']);ports.add(port)
        result.append(dict(rule,host=target_ip(rule['host'])))
    return sorted(result,key=lambda r:r['key'])


def render(rules, external):
    nat=['*nat',':CYBERLAB_DNAT - [0:0]',':CYBERLAB_SNAT - [0:0]']
    filt=['*filter',':CYBERLAB_FORWARD - [0:0]']
    for r in rules:
        dest,port,ext=r['host'],r['port'],r['externalPort']
        nat.extend([f'-A CYBERLAB_DNAT -p tcp -d {external} --dport {ext} -j DNAT --to-destination {dest}:{port}',
                    f'-A CYBERLAB_SNAT -p tcp -d {dest} --dport {port} -j SNAT --to-source {SOURCE_IP}'])
        filt.extend([f'-A CYBERLAB_FORWARD -i {EXTERNAL_IF} -o {LAB_IF} -p tcp -d {dest} --dport {port} -m conntrack --ctstate NEW,ESTABLISHED,RELATED -j ACCEPT',
                     f'-A CYBERLAB_FORWARD -i {LAB_IF} -o {EXTERNAL_IF} -p tcp -s {dest} --sport {port} -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT'])
    nat.extend(['-A CYBERLAB_DNAT -j RETURN','-A CYBERLAB_SNAT -j RETURN','COMMIT'])
    filt.extend(['-A CYBERLAB_FORWARD -j RETURN','COMMIT'])
    return '\n'.join(nat+filt)+'\n'


def owned_snapshot(saved):
    # Restore only our chains, never a snapshot of Docker/unrelated firewall state.
    result=[]
    for table,names in CHAINS.items():
        result.append('*'+table)
        result.extend(':'+name+' - [0:0]' for name in names)
        result.extend(line for line in saved.splitlines() if any(line.startswith('-A '+name+' ') for name in names))
        result.append('COMMIT')
    return '\n'.join(result)+'\n'


def ensure_jumps():
    for table,parent,flags,target in [('nat','PREROUTING',['-i',EXTERNAL_IF],'CYBERLAB_DNAT'),
            ('nat','POSTROUTING',['-o',LAB_IF],'CYBERLAB_SNAT'),('filter','FORWARD',[],'CYBERLAB_FORWARD')]:
        base=['iptables','-w','10','-t',table]
        check=subprocess.run(base+['-C',parent]+flags+['-j',target],capture_output=True,timeout=15)
        if check.returncode:
            run(base+['-I',parent,'1']+flags+['-j',target])


def save_state(rules):
    STATE.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd,name=tempfile.mkstemp(dir=STATE.parent,prefix='.rules-')
    try:
        with os.fdopen(fd,'w') as f:
            json.dump(rules,f,sort_keys=True);f.flush();os.fsync(f.fileno())
        os.replace(name,STATE)
        directory=os.open(STATE.parent,os.O_RDONLY|os.O_DIRECTORY)
        try: os.fsync(directory)
        finally: os.close(directory)
    finally:
        if os.path.exists(name): os.unlink(name)


def read_state():
    return json.loads(STATE.read_text()) if STATE.exists() else DEFAULTS


def check_initial_ownership(saved):
    if STATE.exists():
        return
    known={(str(r['externalPort']),r['host']+':'+str(r['port'])) for r in LEGACY_DEFAULTS}
    for line in saved.splitlines():
        if not line.startswith('-A CYBERLAB_DNAT ') or line=='-A CYBERLAB_DNAT -j RETURN':
            continue
        fields=shlex.split(line)
        if '--dport' not in fields or '--to-destination' not in fields or (
                fields[fields.index('--dport')+1],fields[fields.index('--to-destination')+1]) not in known:
            raise Invalid('Existing manual Cyberlab NAT rule found; migrate it before enabling managed NAT')


def apply(rules):
    rules=validate(rules)
    script=render(rules,external_ip())
    saved=run(['iptables-save'])
    check_initial_ownership(saved)
    snapshot=owned_snapshot(saved)
    # --noflush replaces only explicitly declared user chains. Test before apply;
    # rollback handles partial commits across the nat and filter tables.
    run(['iptables-restore','--wait','10','--noflush','--test'],script)
    try:
        run(['iptables-restore','--wait','10','--noflush'],script)
        ensure_jumps()
        run(['sysctl','-w','net.ipv4.ip_forward=1'])
        save_state(rules)
    except Exception:
        run(['iptables-restore','--wait','10','--noflush'],snapshot)
        raise
    return rules


class Server(socketserver.UnixStreamServer):
    allow_reuse_address=True


def capture_request(action,body):
    # Optional module is installed only with capture. Keep keys on the host;
    # the existing Unix socket exposes only the fixed capture operations.
    path=Path('/opt/cyberlab-capture/control.py')
    if not path.is_file(): raise Invalid('Capture is not installed')
    spec=importlib.util.spec_from_file_location('capture_control_broker',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.request(action,body)


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_POST(self):
        status=200
        try:
            size=int(self.headers.get('Content-Length','0'))
            capture=self.path in ('/capture/ports','/capture/status','/capture/start','/capture/stop','/capture/restart-viewer')
            if not 0<size<=65536 or (not capture and self.path not in ('/validate','/allocate','/apply')):
                raise Invalid('Invalid NAT request')
            body=json.loads(self.rfile.read(size))
            if capture:
                response=capture_request(self.path.rsplit('/',1)[1],body)
            else:
                if not isinstance(body,dict) or set(body)!={'rules'}:
                    raise Invalid('Expected rules')
                with locked():
                    rules=apply(body['rules']) if self.path=='/apply' else validate(body['rules'],allocate=self.path=='/allocate')
                response=dict(rules=rules)
        except (Invalid,ValueError) as error:
            status=409;response=dict(error=str(error))
        except RuntimeError as error:
            status=503;response=dict(error=str(error) if self.path.startswith('/capture/') else 'NAT apply failed; host rules require retry')
        except Exception:
            status=503;response=dict(error='NAT apply failed; host rules require retry')
        data=json.dumps(response).encode()
        self.send_response(status);self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)

    def setup(self):
        self.request.settimeout(30)
        super().setup()


def main():
    if os.geteuid()!=0:
        raise SystemExit('Run on the GUACVM host as root')
    command=sys.argv[1] if len(sys.argv)>1 else ''
    if command=='serve':
        Path(SOCKET).parent.mkdir(parents=True,exist_ok=True,mode=0o750)
        Path(SOCKET).unlink(missing_ok=True)
        with Server(SOCKET,Handler) as server:
            os.chmod(SOCKET,0o600)
            server.serve_forever()
    elif command in ('apply','remove','status'):
        with locked():
            if command=='status':
                print(json.dumps(read_state(),indent=2))
                print(run(['iptables-save']))
            else:
                # remove clears live rules but retains desired state for next apply.
                if command=='apply': apply(read_state())
                else: run(['iptables-restore','--wait','10','--noflush'],render([],external_ip()))
    else:
        raise SystemExit('Usage: nat_manager.py {serve|apply|remove|status}')


if __name__=='__main__':
    main()

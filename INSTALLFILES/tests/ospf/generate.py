"""Generate real, wholly synthetic FRR lab captures; never capture a host interface."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import socket
import struct
import subprocess
import tempfile
import time

ROOT=Path(__file__).resolve().parents[3]
LAB=ROOT/'INSTALLFILES/DOCKERFILES/OSPF-ANALYSIS'
GOOD_KEY='LabOspfMD5Key'  # Intentionally public teaching key; never a production secret.
CASES={1:'normal',2:'md5',3:'bad-key',4:'bad-area',5:'bad-mask',6:'bad-subnet',
       7:'stub',8:'totally-stub',9:'nssa',10:'totally-nssa'}


class Lab:
    def __init__(self,output):
        self.output=output
        self.env=dict(os.environ,OSPF_OUTPUT_DIR=str(output),COMPOSE_PROJECT_NAME=f'ospf-ci-{os.getpid()}')
        self.processes=[]
    def compose(self,*args,check=True,input=None):
        result=subprocess.run(['docker','compose','-f',str(LAB/'compose.yaml'),*args],
            env=self.env,input=input,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        if check and result.returncode:raise RuntimeError('Compose '+str(args)+': '+result.stdout[-7000:])
        return result.stdout
    def shell(self,node,script):return self.compose('exec','-T',node,'bash','-ec',script)
    def config(self,node,commands):
        args=['exec','-T',node,'vtysh','-c','configure terminal']
        for command in commands:args+=['-c',command]
        output=self.compose(*args)
        if re.search(r'% (Unknown|Ambiguous|Command incomplete)|Can.t find|not running|Failure to',output,re.I):
            raise RuntimeError(f'{node} configuration: {output}')
    def interface(self,node,ip):
        rows=json.loads(self.compose('exec','-T',node,'ip','-j','-4','address'))
        return next(r['ifname'] for r in rows if any(a.get('local')==ip for a in r['addr_info']))
    def base(self,node,rid,looparea):
        self.config(node,['router ospf',f'ospf router-id {rid}',
            'log-adjacency-changes detail','exit','interface lo',f'ip address 172.20.0.{node[1:]}/32',
            f'ip ospf area {looparea}','exit'])
    def ospf_if(self,node,iface,area,priority=100,key=None):
        commands=[f'interface {iface}','ip ospf network broadcast','ip ospf hello-interval 2',
                  'ip ospf dead-interval 8',f'ip ospf priority {priority}']
        if key:commands+=['ip ospf authentication message-digest',f'ip ospf message-digest-key 1 md5 {key}']
        commands+=[f'ip ospf area {area}','exit']
        self.config(node,commands)
    def neighbors(self,node):return self.compose('exec','-T',node,'vtysh','-c','show ip ospf neighbor')
    def wait_full(self,node,rids,seconds=50):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            text=self.neighbors(node)
            if all(any(line.lstrip().startswith(rid+' ') and 'Full/' in line for line in text.splitlines()) for rid in rids):return text
            time.sleep(2)
        raise RuntimeError(f'Neighbors not Full on {node}:\n{text}')
    def capture(self,iface,name):
        log=(self.output/(name+'.capture.log')).open('w')
        process=subprocess.Popen(['docker','compose','-f',str(LAB/'compose.yaml'),
            'exec','-T','r1','tcpdump','-Z','root','-ni',iface,'-s','0','-U',
            '-w','/captures/'+name+'.pcap'],env=self.env,stdout=log,stderr=log)
        self.processes.append((process,log))
    def stop_capture(self):
        self.compose('exec','-T','r1','pkill','-INT','tcpdump',check=False)
        for process,log in self.processes:
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:process.terminate();process.wait(timeout=5)
            log.close()
        self.processes.clear()
    def background(self):
        cert=self.compose('exec','-T','web','cat','/tmp/ospf-background/server.crt')
        self.compose('exec','-T','r2','tee','/tmp/training-web.crt',input=cert)
        # All traffic terminates inside this lab. The TLS key never leaves web.
        script=r'''for i in $(seq 1 200); do
          for page in health orders help; do
            curl --noproxy '*' -fsS --max-time 2 http://10.210.10.100/$page -o /dev/null || true
          done
          curl --noproxy '*' -fsS --max-time 2 --cacert /tmp/training-web.crt --resolve training-web.lab:443:10.210.10.100 https://training-web.lab/api/inventory -o /dev/null || true
          dig +tries=1 +time=1 @10.210.10.100 training-web.lab A >/dev/null || true
          ping -c 1 -W 1 10.210.10.100 >/dev/null || true
          python3 -c 'import socket; s=socket.create_connection(("10.210.10.100",9000),2); s.sendall(b"inventory-poll"); s.recv(4096); s.close()' 2>/dev/null || true
          sleep 0.5
        done'''
        log=(self.output/'background.log').open('a')
        p=subprocess.Popen(['docker','compose','-f',str(LAB/'compose.yaml'),'exec','-T','r2','bash','-ec',script],env=self.env,stdout=log,stderr=log)
        return p,log


def fields(path,filter,field):
    result=subprocess.run(['tshark','-r',str(path),'-Y',filter,'-T','fields','-e',field],
                           text=True,capture_output=True)
    if result.returncode:
        raise RuntimeError(f'TShark could not read {path.name} (exit {result.returncode}): {result.stderr.strip()}')
    return [s for s in result.stdout.splitlines() if s]


def lsa_records(path):
    """Associate each LSA's own type/ID/mask; a packet can contain many LSAs."""
    with tempfile.TemporaryDirectory() as directory:
        raw=Path(directory)/'ethernet.pcap'
        subprocess.run(['editcap','-F','pcap',str(path),str(raw)],check=True)
        data=raw.read_bytes()
    endian='<' if data[:4] in (b'\xd4\xc3\xb2\xa1',b'\x4d\x3c\xb2\xa1') else '>'
    assert struct.unpack_from(endian+'I',data,20)[0]==1,'Expected Ethernet capture'
    pos=24;records=[]
    while pos+16<=len(data):
        length=struct.unpack_from(endian+'I',data,pos+8)[0]
        packet=data[pos+16:pos+16+length];pos+=16+length
        if len(packet)<34 or packet[12:14]!=b'\x08\x00':continue
        ip=packet[14:];ihl=(ip[0]&15)*4
        if ip[9]!=89:continue
        ospf=ip[ihl:]
        if len(ospf)<28 or ospf[0]!=2 or ospf[1]!=4:continue
        count=struct.unpack_from('!I',ospf,24)[0];offset=28
        for _ in range(count):
            assert offset+20<=len(ospf),'Truncated LSA'
            lsa=ospf[offset:];size=struct.unpack_from('!H',lsa,18)[0]
            assert size>=20 and offset+size<=len(ospf),'Invalid LSA size'
            records.append({'type':lsa[3],'id':socket.inet_ntoa(lsa[4:8]),
                'advertising_router':socket.inet_ntoa(lsa[8:12]),
                'mask':socket.inet_ntoa(lsa[20:24]) if lsa[3] in (3,5,7) else None})
            offset+=size
    return records


def validate_case(output,number,kind,state):
    branch=output/f'{number:02d}-branch.pcapng'
    total=len(fields(branch,'frame','frame.number'))
    ospf=len(fields(branch,'ospf','frame.number'))
    required_protocols={p:len(fields(branch,p,'frame.number')) for p in ('http','tls','tcp','icmp','dns','arp')}
    assert all(v>=2 for k,v in required_protocols.items() if k!='arp'),required_protocols
    assert total-ospf>=200 and ospf/total<0.5,(total,ospf)
    assert not fields(branch,'_ws.malformed','frame.number'),'Malformed packets in '+branch.name
    messages={int(n) for n in fields(branch,'ospf','ospf.msg')}
    failed=number in (3,4,5,6)
    peer_lines=[l for l in state.splitlines() if l.lstrip().startswith('3.3.3.3 ')]
    if failed:
        assert not any('Full/' in l for l in peer_lines),state
        assert messages=={1},messages
    else:
        assert any('Full/' in l for l in peer_lines),state
        assert {1,2,3,4,5}<=messages,messages
    auth={int(n) for n in fields(branch,'ospf','ospf.auth.type')}
    assert auth==({2} if number in (2,3) else {0}),auth
    lsas=lsa_records(branch)
    types={l['type'] for l in lsas}
    if kind=='normal':assert {1,2,3,4,5}<=types,types
    if kind in ('stub','totally-stub','nssa','totally-nssa'):
        assert not {4,5}&types,types
        assert {1,2,3}<=types,types
        if 'nssa' in kind:
            assert 7 in types,types
            core=output/f'{number:02d}-backbone.pcapng'
            assert any(l['type']==5 and l['id']=='198.51.100.0' and l['mask']=='255.255.255.0' for l in lsa_records(core)),'Missing translated Type 5'
        else:assert 7 not in types,types
        summaries={l['id'] for l in lsas if l['type']==3}
        if kind.startswith('totally'):assert summaries=={'0.0.0.0'},summaries
        elif kind=='stub':assert '0.0.0.0' in summaries and len(summaries)>1,summaries
        else:assert any(s!='0.0.0.0' for s in summaries),summaries
    return {'case':number,'kind':kind,'frames':total,'ospf_frames':ospf,
            'packet_types':sorted(messages),'lsa_types_in_updates':sorted(types),
            'background':required_protocols,'r1_neighbors':state}


def generate(output,only=None):
    output.mkdir(parents=True,exist_ok=True)
    lab=Lab(output);reports=[]
    lab.compose('build','r1')
    for number,kind in CASES.items():
        if only and number not in only:continue
        print(f'CASE {number:02d}: {kind}',flush=True)
        bg=None
        try:
            lab.compose('up','-d','--wait')
            for node in ('r1','r2','r3','r4','r5'):lab.base(node,f'{node[1:]}.{node[1:]}.{node[1:]}.{node[1:]}','0.0.0.20' if node=='r5' else ('0.0.0.10' if node in ('r3','r4') else '0.0.0.0'))
            iface={node:{} for node in ('r1','r2','r3','r4','r5')}
            for node,ip,role in [('r1','10.210.0.1','core'),('r1','10.210.10.1','branch'),('r2','10.210.0.2','core'),('r2','10.210.20.2','remote'),('r3','10.210.10.3','branch'),('r4','10.210.10.4','branch'),('r5','10.210.20.5','remote')]:iface[node][role]=lab.interface(node,ip)
            for node in ('r1','r2'):lab.ospf_if(node,iface[node]['core'],'0.0.0.0')
            for node in ('r2','r5'):lab.ospf_if(node,iface[node]['remote'],'0.0.0.20')
            lab.config('r5',['ip route 203.0.113.0/24 Null0','router ospf','redistribute static','exit'])
            lab.wait_full('r1',['2.2.2.2']);lab.wait_full('r2',['5.5.5.5'])
            if kind in ('stub','totally-stub','nssa','totally-nssa'):
                area='nssa' if 'nssa' in kind else 'stub'
                for node in ('r1','r3','r4'):
                    option=' no-summary' if node=='r1' and kind.startswith('totally') else ''
                    lab.config(node,['router ospf',f'area 0.0.0.10 {area}{option}','exit'])
            if number not in (7,8):lab.config('r3',['ip route 198.51.100.0/24 Null0','router ospf','redistribute static','exit'])
            if kind in ('bad-mask','bad-subnet'):
                dev=iface['r3']['branch'];new='10.210.10.3/25' if kind=='bad-mask' else '10.210.11.3/24'
                lab.shell('r3',f'ip address del 10.210.10.3/24 dev {dev}; ip address add {new} dev {dev}')
            lab.capture(iface['r1']['branch'],f'{number:02d}-branch')
            if number in (1,7,8,9,10):lab.capture(iface['r1']['core'],f'{number:02d}-backbone')
            time.sleep(1)
            key=GOOD_KEY if number in (2,3) else None
            lab.ospf_if('r1',iface['r1']['branch'],'0.0.0.10',200,key)
            bg=lab.background()
            lab.ospf_if('r3',iface['r3']['branch'],'0.0.0.11' if number==4 else '0.0.0.10',100,'WrongOspfKey' if number==3 else key)
            if number not in (3,4,5,6):
                lab.ospf_if('r4',iface['r4']['branch'],'0.0.0.10',0,key)
                lab.wait_full('r1',['3.3.3.3','4.4.4.4'])
                time.sleep(18)
            else:time.sleep(28)
            state=lab.neighbors('r1')
            for node in ('r1','r3'):
                for command,label in [('show ip ospf neighbor','neighbors'),('show ip ospf database','database'),('show ip route ospf','routes'),('show running-config','config')]:
                    (output/f'{number:02d}-{node}-{label}.txt').write_text(lab.compose('exec','-T',node,'vtysh','-c',command),encoding='utf-8')
            lab.stop_capture()
            for raw in output.glob(f'{number:02d}-*.pcap'):
                subprocess.run(['editcap','-F','pcapng',str(raw),str(raw.with_suffix('.pcapng'))],check=True)
                raw.unlink()
            reports.append(validate_case(output,number,kind,state))
            (output/'instructor-validation.json').write_text(json.dumps(reports,indent=2)+'\n',encoding='utf-8')
            print('PASS',number,reports[-1]['frames'],'frames',flush=True)
        finally:
            if lab.processes:lab.stop_capture()
            if bg:
                bg[0].terminate()
                try:bg[0].wait(timeout=5)
                except subprocess.TimeoutExpired:bg[0].kill();bg[0].wait()
                bg[1].close()
            log=lab.compose('logs','--no-color',check=False)
            (output/f'{number:02d}-container.log').write_text(log,encoding='utf-8')
            lab.compose('down','--remove-orphans',check=False)
    captures=[]
    for path in sorted(output.glob('*.pcapng')):
        captures.append({'file':path.name,'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                         'capture_point':'R1 branch area link' if 'branch' in path.name else 'R1 backbone link'})
    (output/'manifest.json').write_text(json.dumps({'provenance':'Generated by real FRR routers and benign lab-only traffic; no production capture or exported TLS private key.','hello_seconds':2,'dead_seconds':8,'captures':captures},indent=2)+'\n',encoding='utf-8')
    print('COMPLETE',len(reports),'cases and',len(captures),'captures',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--cases',nargs='*',type=int)
    args=parser.parse_args()
    generate(args.output.resolve(),set(args.cases) if args.cases else None)

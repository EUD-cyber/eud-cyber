"""Verify the committed classroom captures, without Docker or live interfaces."""
import hashlib
import json
import argparse
from pathlib import Path
import struct
from generate import CASES, ROOT, fields, lsa_records, validate_case

DATA=ROOT/'INSTALLFILES/TESTFILES/OSPF-PACKET-WIRESHARK'
REPORT=ROOT/'INSTALLFILES/DOCKERFILES/OSPF-ANALYSIS/validation-report.json'


def verify(data=DATA):
    manifest=json.loads((data/'manifest.json').read_text(encoding='utf-8'))
    report=json.loads(REPORT.read_text(encoding='utf-8'))
    expected={f'{n:02d}-branch.pcapng' for n in CASES}
    expected|={f'{n:02d}-backbone.pcapng' for n in (1,7,8,9,10)}
    assert {p.name for p in data.glob('*.pcapng')}==expected
    entries={p['file']:p for p in manifest['captures']}
    assert len(entries)==len(manifest['captures'])==15 and set(entries)==expected
    assert {p['case'] for p in report}==set(CASES)
    assert manifest['hello_seconds']==2 and manifest['dead_seconds']==8
    for name in sorted(expected):
        path=data/name;raw=path.read_bytes();entry=entries[name]
        assert len(raw)==entry['bytes'],name
        assert hashlib.sha256(raw).hexdigest()==entry['sha256'],name
        # A PCAPNG Decryption Secrets Block would make the no-key claim false.
        pos=0;endian='<'
        while pos<len(raw):
            if raw[pos:pos+4]==b'\x0a\x0d\x0d\x0a':
                endian='<' if raw[pos+8:pos+12]==b'\x4d\x3c\x2b\x1a' else '>'
            block,length=struct.unpack_from(endian+'II',raw,pos)
            assert length>=12 and length%4==0 and pos+length<=len(raw),name
            assert struct.unpack_from(endian+'I',raw,pos+length-4)[0]==length,name
            assert block!=10,'Unexpected decryption secrets in '+name
            pos+=length
        assert pos==len(raw),name
        assert not fields(path,'_ws.malformed','frame.number'),name
        total=len(fields(path,'frame','frame.number'))
        ospf=len(fields(path,'ospf','frame.number'))
        assert total-ospf>=200 and ospf/total<0.5,(name,total,ospf)
        protocols={p:len(fields(path,p,'frame.number')) for p in ('http','tls','icmp','dns')}
        assert min(protocols.values())>=2,(name,protocols)
        assert len(fields(path,'tcp.port == 9000','frame.number'))>=2,name
        assert {int(v) for v in fields(path,'ospf.msg == 1','ospf.hello.hello_interval')}=={2},name
        assert {int(v) for v in fields(path,'ospf.msg == 1','ospf.hello.router_dead_interval')}=={8},name
        print(name,total,'frames;',ospf,'OSPF;',protocols,flush=True)
    for original in report:
        n=original['case'];assert original['kind']==CASES[n]
        actual=validate_case(data,n,CASES[n],original['r1_neighbors'])
        assert actual==original,('Published capture/report mismatch',n)
    # Faults differ by observable header/address fields, not just missing traffic.
    for n,areas in ((1,{'0.0.0.10'}),(4,{'0.0.0.10','0.0.0.11'})):
        assert set(fields(data/f'{n:02d}-branch.pcapng','ospf','ospf.area_id'))==areas
    assert set(fields(data/'05-branch.pcapng','ospf.msg == 1','ospf.hello.network_mask'))=={'255.255.255.0','255.255.255.128'}
    assert set(fields(data/'06-branch.pcapng','ospf.msg == 1','ip.src'))=={'10.210.10.1','10.210.11.3'}
    assert set(fields(data/'06-branch.pcapng','ospf.msg == 1','ospf.hello.network_mask'))=={'255.255.255.0'}
    # The Hello exercise follows R1/R3, not just whichever other peer exchanges.
    for n in (1,2):
        path=data/f'{n:02d}-branch.pcapng'
        for msg in (2,3,4,5):
            assert fields(path,f'ospf.msg == {msg} && (ospf.srcrouter == 1.1.1.1 || ospf.srcrouter == 3.3.3.3)','frame.number'),(n,msg)
    print('PASS: 15 committed mixed-traffic captures, ten cases, hashes, faults, area policies and NSSA translation.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,default=DATA)
    verify(parser.parse_args().data.resolve())

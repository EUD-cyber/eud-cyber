"""Small Modbus TCP exercise client: read ten registers or write one control."""
import argparse
import json
import socket
import struct


def receive(sock, size):
    data=b''
    while len(data)<size:
        chunk=sock.recv(size-len(data))
        if not chunk: raise RuntimeError('Modbus connection closed early')
        data+=chunk
    return data


def exchange(host, port=502, write=None):
    pdu=b'\x03\x00\x00\x00\x0a' if write is None else b'\x06'+struct.pack('>HH',*write)
    with socket.create_connection((host,port),timeout=5) as sock:
        sock.sendall(struct.pack('>HHHB',1,0,len(pdu)+1,1)+pdu)
        transaction, protocol, length, unit=struct.unpack('>HHHB',receive(sock,7))
        if (transaction,protocol,unit)!=(1,0,1) or not 2<=length<=254: raise RuntimeError('Invalid Modbus response')
        response=receive(sock,length-1)
    if response[0]&128: raise RuntimeError('Modbus exception '+str(response[1]))
    if write is not None:
        if response!=pdu: raise RuntimeError('Unexpected write response')
        return dict(written=list(write))
    if response[:2]!=b'\x03\x14' or len(response)!=22: raise RuntimeError('Unexpected read response')
    names=['tick','value','target','actuator','enabled','automatic','disturbance','alarm','model','reads']
    return dict(zip(names,struct.unpack('>10H',response[2:])))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host',default='192.168.3.20')
    parser.add_argument('--port',type=int,default=502)
    parser.add_argument('--write',type=int,nargs=2,metavar=('ADDRESS','VALUE'))
    args=parser.parse_args()
    print(json.dumps(exchange(args.host,args.port,args.write)))

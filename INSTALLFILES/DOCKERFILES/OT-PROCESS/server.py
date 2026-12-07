"""Synthetic tank/cooling process with a bounded Modbus TCP register interface.

Teaching simulator, not an OpenPLC runtime or a complete Modbus implementation.
Only unit 1 and functions 03/04/06/16 are implemented. Addresses are zero-based.
"""
import json
import os
import socketserver
import struct
import threading
import time
from datetime import datetime, timezone


def emit(event,**fields):
    print(json.dumps(dict(timestamp=datetime.now(timezone.utc).isoformat(),event=event,**fields)),flush=True)


class Process:
    def __init__(self, model='water-tank'):
        if model not in ('water-tank', 'cooling'): raise ValueError('Unknown model')
        self.model = model
        self.lock = threading.Lock()
        self.registers = [0, 500 if model=='water-tank' else 250,
                          600 if model=='water-tank' else 220, 0, 1, 1, 20, 0,
                          1 if model=='water-tank' else 2, 0]
        self.value = float(self.registers[1])

    def step(self, seconds=1):
        with self.lock:
            r = self.registers
            r[0] = (r[0] + 1) % 65536
            if not r[4]:
                r[3] = 0
            elif r[5]:
                error = r[2]-self.value if self.model=='water-tank' else self.value-r[2]
                r[3] = int(max(0, min(100, error*4)))
            if self.model=='water-tank':
                self.value = max(0, min(1000, self.value+(r[3]*.10-r[6]*.10)*seconds))
                r[7] = int(self.value < 50 or self.value > 950)
            else:
                self.value = max(0, min(800, self.value+((300-self.value)*.02+r[6]*.10-r[3]*.10)*seconds))
                r[7] = int(self.value > 400)
            r[1] = round(self.value)
            return dict(model=self.model, tick=r[0], value=r[1], target=r[2], actuator=r[3], alarm=r[7])

    def pdu(self, payload, peer=None):
        if not payload: return b'\x80\x03'
        function = payload[0]
        try:
            with self.lock:
                r = self.registers
                if function in (3, 4):
                    if len(payload)!=5: raise ValueError(3)
                    address, count = struct.unpack('>HH', payload[1:])
                    if not 1<=count<=125: raise ValueError(3)
                    if address+count>len(r): raise ValueError(2)
                    r[9] = (r[9]+1) % 65536
                    return bytes([function, count*2])+struct.pack('>'+str(count)+'H', *r[address:address+count])
                if function==6:
                    if len(payload)!=5: raise ValueError(3)
                    address, value = struct.unpack('>HH', payload[1:]); values=[value]
                elif function==16:
                    if len(payload)<6: raise ValueError(3)
                    address, count, size=struct.unpack('>HHB',payload[1:6])
                    if not 1<=count<=123 or size!=count*2 or len(payload)!=6+size: raise ValueError(3)
                    values=list(struct.unpack('>'+str(count)+'H',payload[6:]))
                else:
                    return bytes([function|128, 1])
                limits={2:(0,1000 if self.model=='water-tank' else 800),3:(0,100),4:(0,1),5:(0,1),6:(0,100)}
                # Validate the entire write before changing any register.
                for offset, value in enumerate(values):
                    if address+offset not in limits: raise ValueError(2)
                    low, high=limits[address+offset]
                    if not low<=value<=high: raise ValueError(3)
                previous=r[address:address+len(values)]
                r[address:address+len(values)] = values
                emit('modbus_write',model=self.model,address=address,previous=previous,values=values,source=peer)
                return payload if function==6 else bytes([16])+struct.pack('>HH',address,len(values))
        except ValueError as error:
            return bytes([function|128, int(error.args[0])])


def receive(sock, size):
    result = b''
    while len(result)<size:
        chunk=sock.recv(size-len(result))
        if not chunk: return None
        result+=chunk
    return result


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.settimeout(10)
        try:
            while True:
                header=receive(self.request,7)
                if header is None: return
                transaction, protocol, length, unit=struct.unpack('>HHHB',header)
                if protocol!=0 or not 2<=length<=254: return
                payload=receive(self.request,length-1)
                if payload is None: return
                reply=self.server.process.pdu(payload,peer=self.client_address[0]) if unit==1 else bytes([payload[0]|128,11])
                self.request.sendall(struct.pack('>HHHB',transaction,0,len(reply)+1,unit)+reply)
        except (OSError, TimeoutError):
            return


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address=True
    daemon_threads=True
    request_queue_size=16


def main():
    process=Process(os.environ.get('MODEL','water-tank'))
    publisher=None
    if os.environ.get('MQTT_HOST'):
        import paho.mqtt.client as mqtt
        publisher=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id='cyberlab-'+process.model)
        publisher.reconnect_delay_set(min_delay=2,max_delay=30)
        publisher.connect_async(os.environ['MQTT_HOST'],int(os.environ.get('MQTT_PORT','1883')),30)
        publisher.loop_start()
    def clock():
        while True:
            sample=process.step()
            if publisher is not None: publisher.publish('cyberlab/ot/'+process.model,json.dumps(sample),qos=0,retain=False)
            time.sleep(1)
    threading.Thread(target=clock,daemon=True).start()
    with Server(('0.0.0.0',1502),Handler) as server:
        server.process=process
        emit('ready',model=process.model,port=1502)
        server.serve_forever()


if __name__=='__main__':main()

"""Exercise the real guacd VNC protocol in disposable Android acceptance tests."""
import base64
from pathlib import Path
import socket
import time


def probe(host='127.0.0.1',port=4822,*,target='172.20.0.240',password,output,type_text=None,click=(911,730)):
    with socket.create_connection((host,port),timeout=10) as stream:
        stream.settimeout(10)
        def exact(count):
            data=b''
            while len(data)<count:
                part=stream.recv(count-len(data))
                if not part:raise RuntimeError('guacd closed the connection')
                data+=part
            return data
        def read():
            result=[]
            while True:
                digits=b''
                while True:
                    char=exact(1)
                    if char==b'.':break
                    if char not in b'0123456789' or len(digits)>9:raise RuntimeError('Invalid Guacamole protocol length')
                    digits+=char
                count=int(digits)
                if count>16*1024**2:raise RuntimeError('Oversized Guacamole instruction')
                result.append(exact(count).decode('utf-8'))
                separator=exact(1)
                if separator==b';':return result
                if separator!=b',':raise RuntimeError('Invalid Guacamole instruction separator')
        def send(*values):
            values=[str(value).encode('utf-8') for value in values]
            stream.sendall(b','.join(str(len(v)).encode()+b'.'+v for v in values)+b';')
        send('select','vnc')
        arguments=read()
        if arguments[0]!='args':raise RuntimeError('guacd did not request connection arguments')
        values={'hostname':target,'port':'5900','password':password,'read-only':'false','color-depth':'24'}
        send('size',1280,800,96)
        send('audio');send('video');send('image','image/png','image/jpeg')
        send('timezone','UTC')
        send('connect',*[name if name.startswith('VERSION_') else values.get(name,'') for name in arguments[1:]])
        ready=False;image=None;image_stream=None;chunks=[];clicked=False
        end=time.monotonic()+15
        while time.monotonic()<end:
            instruction=read();kind=instruction[0]
            if kind=='error':raise RuntimeError('guacd reported: '+instruction[1])
            if kind=='ready':ready=True
            if kind=='sync':send('sync',*instruction[1:])
            if kind=='img' and image_stream is None and instruction[3]=='0' and instruction[4]=='image/png':
                image_stream=instruction[1]
            if kind=='blob' and instruction[1]==image_stream:
                chunks.append(base64.b64decode(instruction[2]))
            if kind=='end' and instruction[1]==image_stream and chunks:
                image=b''.join(chunks)
                # The initial cursor/offscreen buffers are not proof of an
                # Android desktop. Require a substantial primary-layer update.
                if len(image)<1024:
                    image=None;image_stream=None;chunks=[]
                    continue
                Path(output).write_bytes(image)
                send('mouse',*click,0);send('mouse',*click,1);send('mouse',*click,0)
                if type_text:
                    time.sleep(0.5)
                    for character in type_text:
                        send('key',ord(character),1);send('key',ord(character),0)
                        time.sleep(0.02)
                clicked=True
                break
        if not ready or not image or not clicked:
            raise RuntimeError('guacd did not produce an authenticated Android image/input session')
        time.sleep(1)  # Allow the real VNC backend to consume the input queue.
        send('disconnect')
        return dict(ready=ready,png_bytes=len(image),mouse_sent=clicked)


if __name__=='__main__':
    import argparse,json
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--password',required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--type-text')
    parser.add_argument('--click',type=int,nargs=2,default=(911,730))
    args=parser.parse_args()
    print(json.dumps(probe(password=args.password,output=args.output,type_text=args.type_text,click=args.click)))

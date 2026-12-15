"""Small real RFB client for isolated Android boot/auth/input acceptance tests."""
import socket
import struct


class Client:
    def __init__(self, host, port, password, *, unix=None):
        from cryptography.hazmat.primitives.ciphers import Cipher, modes
        try:
            from cryptography.hazmat.decrepit.ciphers.algorithms import TripleDES
        except ImportError:
            from cryptography.hazmat.primitives.ciphers.algorithms import TripleDES
        if unix:
            self.socket=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
            self.socket.settimeout(15);self.socket.connect(str(unix))
        else:
            self.socket = socket.create_connection((host, port), timeout=15)
        self.socket.settimeout(15)
        banner = self.read(12)
        if banner not in (b'RFB 003.008\n', b'RFB 003.007\n'):
            raise RuntimeError('Unexpected VNC protocol')
        self.socket.sendall(banner)
        count = self.read(1)[0]
        methods = self.read(count)
        if 2 not in methods or 1 in methods:
            raise RuntimeError('VNC must require password authentication')
        self.socket.sendall(b'\x02')
        challenge = self.read(16)
        key = bytes(int(f'{b:08b}'[::-1], 2) for b in password.encode('ascii')[:8].ljust(8,b'\0'))
        # TripleDES with the same 8-byte key repeated implements VNC's DES.
        encryptor = Cipher(TripleDES(key*3), modes.ECB()).encryptor()
        self.socket.sendall(encryptor.update(challenge)+encryptor.finalize())
        if self.read(4) != b'\0\0\0\0':
            raise RuntimeError('VNC password authentication failed')
        self.socket.sendall(b'\x01')
        header = self.read(24)
        self.width, self.height = struct.unpack('>HH', header[:4])
        length = struct.unpack('>I', header[20:])[0]
        if length > 1024**2 or not (1 <= self.width <= 8192 and 1 <= self.height <= 8192):
            raise RuntimeError('Invalid VNC desktop geometry/name')
        self.name = self.read(length).decode(errors='replace')
        pixel_format = struct.pack('>BBBBHHHBBBxxx',32,24,0,1,255,255,255,16,8,0)
        self.socket.sendall(b'\0\0\0\0'+pixel_format)
        self.socket.sendall(b'\x02\0\0\x01'+struct.pack('>i',0))

    def read(self, length):
        data = bytearray()
        while len(data) < length:
            chunk = self.socket.recv(length-len(data))
            if not chunk:
                raise RuntimeError('VNC closed the connection')
            data.extend(chunk)
        return bytes(data)

    def screenshot(self):
        from PIL import Image
        self.socket.sendall(struct.pack('>BBHHHH',3,0,0,0,self.width,self.height))
        screen = Image.new('RGB',(self.width,self.height))
        while True:
            kind = self.read(1)[0]
            if kind == 2:
                continue  # Bell.
            if kind != 0:
                raise RuntimeError('Unexpected VNC message during screenshot')
            self.read(1)
            rectangles = struct.unpack('>H',self.read(2))[0]
            for _ in range(rectangles):
                x,y,width,height,encoding = struct.unpack('>HHHHi',self.read(12))
                if encoding != 0 or width*height > 8192**2:
                    raise RuntimeError('Unexpected VNC rectangle encoding/size')
                pixels = self.read(width*height*4)
                tile = Image.frombytes('RGB',(width,height),pixels,'raw','BGRX')
                screen.paste(tile,(x,y))
            if rectangles:
                return screen

    def click(self, x, y):
        for buttons in (1,0):
            self.socket.sendall(struct.pack('>BBHH',5,buttons,x,y))

    def key(self, keysym):
        for down in (1,0):
            self.socket.sendall(struct.pack('>BBHI',4,down,0,keysym))

    def close(self):
        self.socket.close()

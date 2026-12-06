"""Bounded serial login and commands; never print the credential-bearing stream."""
import base64
from pathlib import Path
import re
import shlex
import socket
import time
import uuid
from guest_config import switch_settings


class Console:
    def __init__(self, path):
        self.socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.socket.settimeout(1)
        self.socket.connect(str(path))
        self.buffer = b''

    def send(self, value):
        self.socket.sendall((value + '\n').encode())

    def expect(self, pattern, timeout=120):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            match = re.search(pattern, self.buffer)
            if match:
                output = self.buffer[:match.end()]
                self.buffer = self.buffer[match.end():]
                return output, match
            try:
                data = self.socket.recv(65536)
            except socket.timeout:
                continue
            if not data:
                raise RuntimeError('SONiC serial connection closed')
            self.buffer = (self.buffer + data)[-262144:]
        raise RuntimeError('SONiC serial timeout; inspect qm terminal (Ctrl+O closes it)')

    def run(self, command, timeout=120, *, label='serial command'):
        marker = 'CYBERLAB_' + uuid.uuid4().hex
        self.send(command + "; printf '\\n" + marker + ":%s\\n' \"$?\"")
        output, match = self.expect(marker.encode() + rb':([0-9]+)\r?\n', timeout)
        if int(match[1]):
            detail = re.search(rb'(?:^|\n)CYBERLAB_SONIC_ERROR: ([^\r\n]+)', output)
            reason = ': ' + detail[1][:1000].decode('utf-8', errors='replace') if detail else '; inspect /var/lib/cyberlab/bootstrap.log in the VM'
            raise RuntimeError(f'SONiC bootstrap command failed during {label} (exit {int(match[1])})' + reason)
        return output

    def close(self):
        self.socket.close()


def provision(vmid, lan=1, address=None, *, components=None):
    settings = switch_settings(lan, address)
    print('SONiC: waiting for the serial login prompt...', flush=True)
    console = Console(Path('/run/qemu-server') / f'{vmid}.serial0')
    try:
        console.send('')
        # A previous failed run or a manual console may have left a shell open.
        _, state = console.expect(rb'(login:\s*$|admin@[^\r\n]*[\$#] |(?:root@[^\r\n]*|bash[^\r\n]*)# )\s*$', 900)
        if state[1].lstrip().startswith(b'login:'):
            console.send('admin')
            print('SONiC: logging in and obtaining administrator access...', flush=True)
            console.expect(rb'[Pp]assword:\s*$')
            console.send('YourPaSsWoRd')
            console.expect(rb'admin@[^\r\n]*[\$#] ', 120)
        # Standard VS admin may require a password for the first sudo invocation.
        console.send("sudo -S -p 'CYBERLAB_SUDO:' /bin/bash --noprofile --norc")
        _, match = console.expect(rb'(CYBERLAB_SUDO:|(?:root@[^\r\n]*|bash[^\r\n]*)# )\s*$', 30)
        if match[1] == b'CYBERLAB_SUDO:':
            console.send('YourPaSsWoRd')
            console.expect(rb'(?:root@[^\r\n]*|bash[^\r\n]*)# ', 30)
        console.run('test "$(id -u)" = 0', label='administrator access check')
        console.run('umask 077; mkdir -p /var/lib/cyberlab; : > /var/lib/cyberlab/guest-config.b64', label='bootstrap directory preparation')
        payload = base64.b64encode(Path(__file__).with_name('guest_config.py').read_bytes()).decode()
        print('SONiC: transferring the switch configuration script...', flush=True)
        # Stay below the TTY's canonical line limit, including commands and markers.
        for offset in range(0, len(payload), 768):
            console.run("printf '%s' '" + payload[offset:offset+768] + "' >> /var/lib/cyberlab/guest-config.b64", label='configuration script transfer')
        console.run('base64 -d /var/lib/cyberlab/guest-config.b64 > /var/lib/cyberlab/guest-config.py', label='configuration script decoding')
        plan = base64.b64encode(Path(__file__).with_name('port-plan.json').read_bytes()).decode()
        console.run(': > /var/lib/cyberlab/port-plan.b64', label='port plan preparation')
        for offset in range(0, len(plan), 768):
            console.run("printf '%s' '" + plan[offset:offset+768] + "' >> /var/lib/cyberlab/port-plan.b64", label='port plan transfer')
        console.run('base64 -d /var/lib/cyberlab/port-plan.b64 > /var/lib/cyberlab/port-plan.json', label='port plan decoding')
        print('SONiC: applying VLAN 100/200/300 and OOBM, reloading services and checking SSH...', flush=True)
        selection=(' --components '+shlex.quote(components)) if components else ''
        output = console.run(f'python3 /var/lib/cyberlab/guest-config.py --lan {lan} --management-ip {shlex.quote(settings["address"])}{selection} > /var/lib/cyberlab/bootstrap.log 2>&1; status=$?; tail -n 1 /var/lib/cyberlab/bootstrap.log; (exit "$status")', 1500, label='VLAN/OOBM configuration and SSH verification')
        if b'CYBERLAB_SONIC_READY' not in output:
            raise RuntimeError('SONiC did not confirm successful configuration')
        console.run(f"ip -4 -o addr show dev eth0 | grep -q '{settings['address']}/24'", label='management IP verification')
    finally:
        console.close()

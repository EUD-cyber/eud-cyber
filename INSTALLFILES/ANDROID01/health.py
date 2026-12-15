"""Bounded Android readiness checks over the hypervisor's local serial socket."""
import base64
from pathlib import Path
import re
import socket
import time
import uuid


def query(path, script, timeout=8):
    token = 'CYBERLAB_'+uuid.uuid4().hex
    payload = f"printf '\\n{token}\\n'\n{script}\nprintf '\\nEND_{token}\\n'\n"
    encoded = base64.b64encode(payload.encode()).decode()
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as stream:
        stream.settimeout(1)
        stream.connect(str(path))
        stream.sendall(('\necho '+encoded+' | base64 -d | sh\n').encode())
        end = time.monotonic()+timeout
        data = b''
        pattern = re.compile(rb'\r?\n'+token.encode()+rb'\r?\n(.*?)\r?\nEND_'+token.encode(), re.S)
        while time.monotonic() < end:
            try:
                chunk = stream.recv(65536)
            except socket.timeout:
                continue
            if not chunk:
                break
            data = (data+chunk)[-1024*1024:]
            match = pattern.search(data)
            if match:
                return match[1].decode(errors='replace').replace('\r', '')
    raise TimeoutError('Android serial command did not complete')


STATUS = '''echo READY=$(getprop sys.cyberlab.ready)
echo BOOT=$(getprop sys.boot_completed)
echo UID=$(id -u)
echo ADB=$(getprop init.svc.adbd)
echo ADBSECURE=$(getprop ro.adb.secure)
echo LOCK=$(cmd lock_settings get-disabled)
echo BOOTID=$(cat /proc/sys/kernel/random/boot_id)
ip -4 address show dev eth0
ip -4 address show dev eth1
'''


def status_ready(output):
    return (all(value in output.splitlines() for value in
                ('READY=1','BOOT=1','UID=0','ADB=stopped','ADBSECURE=1','LOCK=true'))
            and '192.168.4.40/24' in output and '172.20.0.40/24' in output)


def wait_ready(vmid, *, path=None, timeout=600):
    path = Path(path or f'/run/qemu-server/{vmid}.serial0')
    end = time.monotonic()+timeout
    started = time.monotonic()
    while time.monotonic() < end:
        try:
            output = query(path, STATUS, timeout=min(8, max(1,end-time.monotonic())))
            if status_ready(output):
                print('Android ready: disk boot, LAN4 DHCP, OOBM and bootstrap verified; network ADB stopped.', flush=True)
                return dict(boot_id=next(line[7:] for line in output.splitlines() if line.startswith('BOOTID=')),
                            lan4='192.168.4.40', oobm='172.20.0.40', adb='stopped')
        except (OSError, TimeoutError):
            pass
        print(f'Android boot/configuration: waiting | elapsed {int(time.monotonic()-started)}s', flush=True)
        time.sleep(3)
    raise RuntimeError('Android readiness timed out; VM retained. Inspect Proxmox Console/serial and /data/local/cyberlab/bootstrap.log')

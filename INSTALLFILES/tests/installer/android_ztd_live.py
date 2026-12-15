"""Opt-in real Android disk/boot/VNC/reboot acceptance on disposable Linux/KVM."""
import argparse
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from ANDROID01 import disk_image,health
from android_vnc_probe import Client

PINNED_ISO='735cb962ec6bd92b62eb82a812831a38d79a0dfdf12b7973d2d0f7ab001ba68e'


def qmp(path,name,args=None):
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as connection:
        connection.connect(str(path));connection.settimeout(10)
        with connection.makefile('rwb',buffering=0) as stream:
            stream.readline()
            for operation,arguments in (('qmp_capabilities',{}),(name,args or {})):
                stream.write((json.dumps(dict(execute=operation,arguments=arguments))+'\n').encode())
                while True:
                    result=json.loads(stream.readline())
                    if 'error' in result:raise RuntimeError('QMP test operation failed')
                    if 'return' in result:break
            return result['return']


def poweroff(process,serial):
    try:health.query(serial,'reboot -p',timeout=2)
    except (OSError,TimeoutError):pass
    process.wait(timeout=120)
    if process.returncode:raise RuntimeError('Android QEMU did not exit cleanly')


def run(iso,image,artifacts):
    if sys.platform!='linux' or os.geteuid()!=0 or shutil.which('qm'):
        raise ValueError('Run on disposable Linux as root, not on a Proxmox lab host')
    if not Path('/dev/kvm').exists():raise ValueError('Real KVM is required for this acceptance test')
    artifacts=Path(artifacts).resolve();artifacts.mkdir(parents=True,exist_ok=True)
    image=disk_image.build(iso,image,PINNED_ISO,32)
    with tempfile.TemporaryDirectory(prefix='cyberlab-android-live-') as temporary:
        work=Path(temporary)
        firmware=Path('/usr/share/OVMF')
        shutil.copyfile(firmware/'OVMF_VARS_4M.fd',work/'vars.fd')
        subprocess.run(['qemu-img','create','-f','qcow2','-F','qcow2','-b',str(image),str(work/'disk.qcow2')],check=True)
        args=['qemu-system-x86_64','-machine','q35','-accel','kvm','-cpu','host','-smp','2','-m','4096',
            '-drive',f'if=pflash,format=raw,unit=0,readonly=on,file={firmware}/OVMF_CODE_4M.fd',
            '-drive',f'if=pflash,format=raw,unit=1,file={work}/vars.fd',
            '-device','virtio-scsi-pci,id=scsi0','-drive',f'file={work}/disk.qcow2,if=none,id=os,format=qcow2',
            '-device','scsi-hd,drive=os,bootindex=1','-vga','std',
            '-netdev','user,id=lan,net=192.168.4.0/24,host=192.168.4.1,dhcpstart=192.168.4.40',
            '-device','virtio-net-pci,netdev=lan,mac=02:cb:04:00:00:01',
            '-netdev','user,id=mgmt,net=172.20.0.0/24,dhcpstart=172.20.0.40,restrict=on',
            '-device','virtio-net-pci,netdev=mgmt,mac=02:cb:04:01:00:01',
            '-serial',f'unix:{work}/serial.sock,server=on,wait=off',
            '-qmp',f'unix:{work}/qmp.sock,server=on,wait=off',
            '-vnc',f'unix:{work}/vnc.sock,password=on']
        process=None
        log=(artifacts/'qemu.log').open('wb')
        try:
            process=subprocess.Popen(args,stdout=log,stderr=log)
            first=health.wait_ready(1012,path=work/'serial.sock',timeout=300)
            qmp(work/'qmp.sock','set_password',dict(protocol='vnc',password='TestOnly'))
            client=Client('',0,'TestOnly',unix=work/'vnc.sock')
            before=client.screenshot();before.save(artifacts/'android-first-boot.png')
            client.click(911,730);time.sleep(2)
            after=client.screenshot();after.save(artifacts/'android-vnc-input.png')
            client.close()
            if before.tobytes()==after.tobytes():raise RuntimeError('VNC pointer input did not affect Android')
            health.query(work/'serial.sock','echo cyberlab-persistence-ok > /data/local/tmp/cyberlab-test\nsync\n')
            poweroff(process,work/'serial.sock')
            subprocess.run(['qemu-img','snapshot','-c','First_snapshot',str(work/'disk.qcow2')],check=True)
            process=subprocess.Popen(args,stdout=log,stderr=log)
            second=health.wait_ready(1012,path=work/'serial.sock',timeout=300)
            if first['boot_id']==second['boot_id']:raise RuntimeError('Guest did not reboot')
            data=health.query(work/'serial.sock','cat /data/local/tmp/cyberlab-test\n')
            if 'cyberlab-persistence-ok' not in data:raise RuntimeError('User data did not persist')
            qmp(work/'qmp.sock','set_password',dict(protocol='vnc',password='TestOnly'))
            client=Client('',0,'TestOnly',unix=work/'vnc.sock')
            client.screenshot().save(artifacts/'android-after-reboot.png');client.close()
            report=dict(disk_only_boot=True,first_boot=first,second_boot=second,
                        vnc_password_auth=True,vnc_pointer_input=True,data_persisted=True,
                        no_iso_attached=True,baseline_snapshot=True)
            (artifacts/'validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
            print('PASS: real Android disk boot, two NICs, VNC authentication/input, clean snapshot and persistent reboot.',flush=True)
        finally:
            if process and process.poll() is None:
                try:poweroff(process,work/'serial.sock')
                except (OSError,TimeoutError,subprocess.TimeoutExpired):
                    process.terminate()
                    try:process.wait(timeout=5)
                    except subprocess.TimeoutExpired:process.kill();process.wait(timeout=5)
            log.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--iso',type=Path,required=True)
    parser.add_argument('--image',type=Path,required=True)
    parser.add_argument('--artifacts',type=Path,required=True)
    args=parser.parse_args()
    run(args.iso,args.image,args.artifacts)

"""Fixed Big/SONiC wiring, isolated lab identities and host cable preparation."""
import argparse
from datetime import datetime, timezone
import json
import os
import re
import subprocess
from pathlib import Path
import sys
import uuid
import xml.etree.ElementTree as ET

import switch_ports as ports
from guest_config import switch_settings

# Shell variable -> (LAN, Ethernet number). Optional selection never shifts slots.
ENDPOINTS = {
    'OPNSENSE': {'LAN_BRIDGE': (1,0), 'LAN_BRIDGE1': (2,0), 'LAN3_BRIDGE': (3,0)},
    'KALI01': {'BRIDGE': (1,4)}, 'VULNSRV01': {'BRIDGE': (1,8)},
    'KALI02': {'BRIDGE': (1,12)}, 'CLIENT01': {'BRIDGE': (1,16)},
    'TPOT': {'BRIDGE': (1,20)}, 'MRNOBODY': {'BRIDGE': (1,24), 'BRIDGE2': (2,24)},
    'WAZUH': {'BRIDGE': (2,4)}, 'VULNSRV02': {'BRIDGE': (2,8)},
    'APPSRV01': {'BRIDGE': (2,12)},
}


def identity(lab, lan):
    if type(lab) is not int or not 1 <= lab <= 16:
        raise ValueError('Lab must be 1..16')
    result = switch_settings(lan)
    result.update(name=f'SW_LAN{lan}' if lab == 1 else f'L{lab}_SW{lan}',
                  vm_name=f'lab{lab}-sonicsw{lan:02}', management_bridge=f'lab{lab}_oobm',
                  source_bridge=f'lab{lab}_lan{lan}')
    return result


def endpoint_bridges(lab, role):
    if role not in ENDPOINTS:
        raise ValueError('Unknown SONiC endpoint role: ' + role)
    return {variable: identity(lab, lan)['name'] + f'_Eth{number}'
            for variable, (lan, number) in ENDPOINTS[role].items()}


def add_lan3(path):
    tree = ET.parse(path)
    root = tree.getroot()
    interfaces = root.find('interfaces')
    rules = root.find('filter')
    if interfaces is None or rules is None:
        raise ValueError('Missing OPNsense interfaces/filter configuration')
    if interfaces.find('opt3') is not None:
        raise ValueError('OPNsense opt3 already exists; no configuration changed')
    interface = ET.SubElement(interfaces, 'opt3')
    for key, value in [('enable','1'),('if','vtnet4'),('descr','lan3'),('ipaddr','192.168.3.1'),('subnet','24')]:
        ET.SubElement(interface,key).text=value
    rule=ET.SubElement(rules,'rule')
    for key,value in [('type','pass'),('ipprotocol','inet'),('descr','Default allow LAN3 to any rule'),('interface','opt3')]:
        ET.SubElement(rule,key).text=value
    ET.SubElement(ET.SubElement(rule,'source'),'network').text='opt3'
    ET.SubElement(ET.SubElement(rule,'destination'),'any')
    ET.SubElement(rule,'quick').text='1'
    temporary=path.with_suffix('.xml.part')
    tree.write(temporary,encoding='utf-8',xml_declaration=True)
    temporary.replace(path)


def prepare(labs, count=8):
    """Prepare cables only; switch VM creation/bootstrap belongs to tmux."""
    if type(labs) is not int or not 1 <= labs <= 16 or not 8 <= count <= 31:
        raise ValueError('Use 1..16 labs and 8..31 SONiC data cables per switch')
    inventory=json.loads(ports.command('pvesh','get','/cluster/resources','--type','vm','--output-format','json').stdout)
    used={int(guest['vmid']) for guest in inventory}
    original=ports.INTERFACES.read_text()
    if ports.INTERFACES.with_name('interfaces.new').exists():
        raise ports.PortError('Apply/revert pending Proxmox network changes first')
    switches=[];all_rows=[]
    # Validate the complete plan before changing any host network configuration.
    for lab in range(1,labs+1):
        ports.command('ovs-vsctl','br-exists',f'lab{lab}_oobm')
        for lan in (1,2,3):
            settings=identity(lab,lan)
            state_file=ports.STATE/(settings['name']+'.json')
            if state_file.exists():
                raise ports.PortError('Existing switch ownership requires review: '+str(state_file))
            vmid=next((v for v in range(lab*1000+901,(lab+1)*1000) if v not in used),None)
            if vmid is None:
                raise ports.PortError(f'No free switch VMID for lab{lab}')
            used.add(vmid)
            rows=ports.wiring(settings['name'],count)
            for _,bridge,_,_ in rows:
                result=ports.command('ovs-vsctl','br-exists',bridge,check=False)
                if result.returncode != 2:
                    raise ports.PortError('Cable already exists or could not be checked: '+bridge)
            all_rows.extend(rows)
            switches.append((settings,state_file,vmid,rows))
    network=ports.visible_network(original,all_rows)
    backup=ports.STATE/'backups'/('big-prepare-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8])
    ports.atomic_write(backup/'interfaces',original)
    for settings,state_file,vmid,rows in switches:
        ports.atomic_write(state_file,json.dumps(dict(version=2,name=settings['name'],port_naming='sonic',
            switch_vmid=vmid,ports=count,previous_ports=count,network_layout='main'),indent=2)+'\n')
    ports.atomic_write(ports.INTERFACES,network,mode=ports.INTERFACES.stat().st_mode & 0o777)
    for settings,_,vmid,rows in switches:
        for port,bridge,_,_ in rows:
            ports.command('ovs-vsctl','--may-exist','add-br',bridge,'--','set','Bridge',bridge,
                          f'external_ids:cyberlab_switch_vmid={vmid}',f'external_ids:cyberlab_port={port}')
            ports.command('ip','link','set','dev',bridge,'up')
    return [vmid for _,_,vmid,_ in switches]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    bridge=sub.add_parser('bridges');bridge.add_argument('lab',type=int);bridge.add_argument('role')
    xml=sub.add_parser('opnsense');xml.add_argument('file',type=Path)
    sub.add_parser('validate')
    host=sub.add_parser('prepare');host.add_argument('--labs',type=int,required=True)
    host.add_argument('--ports',type=int,default=8)
    args=parser.parse_args()
    if args.command=='validate':
        cpu=int(os.environ.get('SONIC_CPU','2'));memory=int(os.environ.get('SONIC_MEM','4096'))
        disk=os.environ.get('SONIC_HDD','16G');count=int(os.environ.get('SONIC_PORTS','8'))
        if not (1<=cpu<=32 and 2048<=memory<=131072 and re.fullmatch(r'[1-9][0-9]*G',disk)
                and int(disk[:-1])>=16 and 8<=count<=31):
            raise ValueError('SONiC requires CPU 1..32, RAM 2048..131072 MiB, disk >=16G, ports 8..31')
    elif args.command=='bridges':
        for key,value in endpoint_bridges(args.lab,args.role).items(): print(key+'='+value)
    elif args.command=='opnsense': add_lan3(args.file)
    else:
        if not hasattr(os,'geteuid') or os.geteuid()!=0:
            raise ValueError('Run preparation as root on Proxmox')
        import fcntl
        with open('/run/lock/cyberlab-sonic-install.lock','a') as install_lock, open('/run/lock/cyberlab-switch-ports.lock','a') as network_lock:
            fcntl.flock(install_lock,fcntl.LOCK_EX);fcntl.flock(network_lock,fcntl.LOCK_EX)
            print(','.join(map(str,prepare(args.labs,args.ports))))


if __name__=='__main__':
    try: main()
    except (ValueError,OSError,ports.PortError,subprocess.SubprocessError) as error:
        print('SONiC network preparation failed: '+str(error),file=sys.stderr)
        sys.exit(1)

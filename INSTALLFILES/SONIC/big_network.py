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


def check_unused(names):
    # Include snapshots, not only the active VM NIC configuration.
    for file in ports.VM_CONFIGS.glob('*.conf'):
        for line in file.read_text().splitlines():
            if re.match(r'net[0-9]+: ',line) and ports.bridge_of(line.split(': ',1)[1]) in names:
                raise ports.PortError(f'{file.name} still references a switch cable; no automatic reuse')


def check_empty_bridge(bridge, owner=None, *, persistent_owner=False):
    result=ports.command('ovs-vsctl','br-exists',bridge,check=False)
    if result.returncode==2:
        return False
    if result.returncode!=0 or owner is None:
        raise ports.PortError('Cable already exists without matching ownership, or cannot be checked: '+bridge)
    actual=ports.command('ovs-vsctl','--if-exists','get','Bridge',bridge,'external_ids:cyberlab_switch_vmid').stdout.strip().strip('"')
    if actual!=str(owner) and not (persistent_owner and actual in ('','[]')):
        raise ports.PortError('Foreign OVS ownership on '+bridge)
    if ports.command('ovs-vsctl','list-ports',bridge).stdout.strip():
        raise ports.PortError('Cable still has live ports: '+bridge)
    return True


def retained(settings, lab, count, occupied):
    file=ports.STATE/(settings['name']+'.json')
    text=file.read_text() if file.exists() else None
    old=json.loads(text) if text is not None else None
    rows=ports.wiring(settings['name'],count)
    tracked=[];counts=[];styles=[];owner=None
    if old is not None:
        owner=old.get('switch_vmid')
        if old.get('name')!=settings['name'] or old.get('version') not in (1,2) or type(owner) is not int or not lab*1000+901<=owner<(lab+1)*1000:
            raise ports.PortError('Invalid retained switch ownership: '+str(file))
        if owner in occupied:
            raise ports.PortError(f'VMID {owner} still exists; retained switch cannot be overwritten')
        counts=[old.get('ports'),old.get('previous_ports',old.get('ports'))]
        if any(type(n) is not int or not 1<=n<=31 for n in counts):
            raise ports.PortError('Invalid retained port count: '+str(file))
        styles=[old.get('port_naming','ordinal' if old['version']==1 else 'sonic')]
        if old.get('legacy_port_naming'): styles.append(old['legacy_port_naming'])
        if any(style not in ('ordinal','sonic') for style in styles):
            raise ports.PortError('Unknown retained port naming: '+str(file))
        tracked=list({row[1]:row for style in styles for row in ports.wiring(settings['name'],max(counts),style)}.values())
    names={row[1] for row in rows+tracked}
    check_unused(names)
    legacy_file=ports.SNIPPETS/('cyberlab-'+settings['name']+'.cfg')
    legacy_text=legacy_file.read_text() if legacy_file.exists() else None
    if legacy_text is not None and (old is None or not any(legacy_text==ports.snippet(ports.wiring(settings['name'],n,style)) for n in counts for style in styles)):
        raise ports.PortError('Edited/unowned legacy cable snippet: '+str(legacy_file))
    # ifreload can recreate persistent OVS bridges without their external_ids.
    # Only a retained record plus an unchanged persistent stanza proves ownership.
    network=ports.INTERFACES.read_text()
    ports.visible_network(network,tracked,owned=True)
    persistent={row[1] for row in tracked if re.search(r'^iface\s+'+re.escape(row[1])+r'\s',network,re.M)}
    if legacy_text is not None:
        persistent.update(row[1] for row in tracked if re.search(r'^iface\s+'+re.escape(row[1])+r'\s',legacy_text,re.M))
    owned_runtime={name for name in names if check_empty_bridge(name,owner,persistent_owner=name in persistent)}
    for snippet in ports.SNIPPETS.glob('*'):
        if snippet==legacy_file or not snippet.is_file(): continue
        for line in snippet.read_text().splitlines():
            tokens=line.split('#',1)[0].split()
            if tokens and tokens[0] in ('auto','iface') and names.intersection(tokens[1:]):
                raise ports.PortError('Cable also configured in '+str(snippet))
    return dict(settings=settings,state_file=file,old_text=text,owner=owner,rows=rows,
                tracked=tracked,counts=counts,styles=styles,owned_runtime=owned_runtime,
                legacy_file=legacy_file,legacy_text=legacy_text,persistent=persistent)


def prepare(labs, count=8):
    """Reconcile only empty owned cables; switch VM creation belongs to tmux."""
    from cleanup import remove_stanzas
    if type(labs) is not int or not 1<=labs<=16 or not 8<=count<=31:
        raise ValueError('Use 1..16 labs and 8..31 SONiC data cables per switch')
    inventory=json.loads(ports.command('pvesh','get','/cluster/resources','--type','vm','--output-format','json').stdout)
    occupied={int(guest['vmid']) for guest in inventory}
    original=ports.INTERFACES.read_text()
    if ports.INTERFACES.with_name('interfaces.new').exists():
        raise ports.PortError('Apply/revert pending Proxmox network changes first')
    switches=[];reserved=set(occupied)
    # Reserve retained identities first, before allocating IDs for missing roles.
    for lab in range(1,labs+1):
        ports.command('ovs-vsctl','br-exists',f'lab{lab}_oobm')
        for lan in (1,2,3):
            work=retained(identity(lab,lan),lab,count,occupied)
            if work['owner'] is not None:
                if work['owner'] in reserved:
                    raise ports.PortError('Duplicate retained switch VMID')
                reserved.add(work['owner'])
            work['lab']=lab;switches.append(work)
    network=original
    for work in switches:
        lab=work['lab'];vmid=work['owner']
        if vmid is None:
            vmid=next((v for v in range(lab*1000+901,(lab+1)*1000) if v not in reserved),None)
            if vmid is None: raise ports.PortError(f'No free switch VMID for lab{lab}')
            reserved.add(vmid)
        work['vmid']=vmid
        tracked_names={row[1] for row in work['tracked']}
        desired_names={row[1] for row in work['rows']}
        ports.visible_network(network,work['tracked'],owned=True)  # Validate existing owned definitions.
        work['retired']=tracked_names-desired_names
        network=remove_stanzas(network,work['retired'])
        proven=tracked_names|work['owned_runtime']
        network=ports.visible_network(network,[row for row in work['rows'] if row[1] in proven],owned=True)
        network=ports.visible_network(network,[row for row in work['rows'] if row[1] not in proven])
    # Validate everything before backups/mutations; retain a journal until reconciliation completes.
    if ports.INTERFACES.read_text()!=original or ports.INTERFACES.with_name('interfaces.new').exists():
        raise ports.PortError('Host network configuration changed during preparation')
    for work in switches:
        file=work['state_file']
        if (file.read_text() if file.exists() else None)!=work['old_text']:
            raise ports.PortError('Switch ownership changed during preparation')
    backup=ports.STATE/'backups'/('big-prepare-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8])
    ports.atomic_write(backup/'interfaces',original)
    for work in switches:
        if work['old_text'] is not None: ports.atomic_write(backup/work['state_file'].name,work['old_text'])
        if work['legacy_text'] is not None: ports.atomic_write(backup/work['legacy_file'].name,work['legacy_text'])
        state=dict(version=2,name=work['settings']['name'],port_naming='sonic',switch_vmid=work['vmid'],
                   ports=count,previous_ports=max(work['counts'] or [count]),network_layout='main')
        if 'ordinal' in work['styles']: state['legacy_port_naming']='ordinal'
        work['state']=state
        ports.atomic_write(work['state_file'],json.dumps(state,indent=2)+'\n')
    ports.atomic_write(ports.INTERFACES,network,mode=ports.INTERFACES.stat().st_mode & 0o777)
    for work in switches:
        if work['legacy_text'] is not None:
            if work['legacy_file'].read_text()!=work['legacy_text']:
                raise ports.PortError('Legacy snippet changed during preparation')
            work['legacy_file'].unlink()
        for port,bridge,_,_ in work['rows']:
            check_empty_bridge(bridge,work['vmid'],persistent_owner=bridge in work['persistent'])
            ports.command('ovs-vsctl','--may-exist','add-br',bridge,'--','set','Bridge',bridge,
                          f'external_ids:cyberlab_switch_vmid={work["vmid"]}',f'external_ids:cyberlab_port={port}')
            ports.command('ip','link','set','dev',bridge,'up')
        for bridge in sorted(work['retired']):
            check_unused({bridge})
            if check_empty_bridge(bridge,work['vmid'],persistent_owner=bridge in work['persistent']):
                ports.command('ovs-vsctl','--if-exists','del-br',bridge)
        finished=dict(work['state'],previous_ports=count)
        finished.pop('legacy_port_naming',None)
        ports.atomic_write(work['state_file'],json.dumps(finished,indent=2)+'\n')
        if work['old_text'] is not None:
            print('Reused/reconciled unused switch cables: '+work['settings']['name'],file=sys.stderr,flush=True)
    return [work['vmid'] for work in switches]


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

"""Install only the selected VM using the lab's existing shared installer."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from installer_menu import VMS, SINGLE_VMS, sonic_hardware, android_hardware, assignment, positive_integer, disk_gib, summary
from MRNOBODY.single_vm_host import inspect_host


ROOT = Path(__file__).resolve().parent
SWITCH_STATE = Path('/var/lib/cyberlab-switches')


def ask_lab(read=input, write=print):
    while True:
        value = read("Labnummer [1] (Enter = lab1, Q = tilbage): ").strip()
        if value.lower() == "q":
            return None
        try:
            lab = positive_integer(value or "1", "Labnummer")
            if lab > 16:
                raise ValueError("Labnummer skal være 1-16.")
            return lab
        except ValueError as exc:
            write(str(exc))


def single_environment(choice, profiles, environ=None):
    """Use the exact overrides captured alongside the displayed profile row."""
    if choice.get("profile") not in {"Big", "Mini"}:
        raise ValueError("Vælg Big eller Mini.")
    vm = next((vm for vm in SINGLE_VMS if vm[0] == choice.get("vm")), None)
    if vm is None:
        raise ValueError("Ukendt VM.")
    if 'wireshark' in choice and (vm[0] != 'GUACVM' or type(choice['wireshark']) is not bool):
        raise ValueError('Wireshark-valget gælder kun GuacVM og skal være med/uden.')
    if (vm[0] == "MRNOBODY" and choice.get("role") not in {"master", "agent", "standalone"}) or (vm[0] != "MRNOBODY" and choice.get("role") is not None):
        raise ValueError("Ugyldigt rollevalg.")
    if vm[0].startswith('SONIC'):
        row = sonic_hardware(environ, vm[0])
    elif vm[0] == "ANDROID01":
        row = profiles[choice["profile"]].get("android_hardware") or android_hardware(environ)
    else:
        row = next(row for row in profiles[choice["profile"]]["rows"] if row["tag"] == vm[0])
    env = dict(os.environ if environ is None else environ)
    for _, prefix, _, _, _ in SINGLE_VMS:
        for kind in ("CPU", "MEM", "HDD"):
            env.pop(prefix + "_" + kind, None)
    settings = row["settings"]
    allowed = {vm[1] + "_" + kind for kind in ("CPU", "MEM", "HDD")}
    if settings.keys() - allowed:
        raise ValueError("Ugyldige hardwarevariabler for VM'en.")
    for key, value in settings.items():
        disk_gib(value, key) if key.endswith("_HDD") else positive_integer(value, key)
        env[key] = str(value)
    # Clear inherited mode; detect the selected lab's topology after asking its number.
    env["CYBERLAB_NETWORK_MODE"] = "ovs"
    # Every newly created Single OPNsense includes the LAN3/OT gateway, even
    # when OT-SRV01 will be installed afterwards in a separate menu action.
    env["CYBERLAB_OT_ENABLED"] = "1" if vm[0] == "OPNSENSE" else "0"
    env["CYBERLAB_MOBILE_ENABLED"] = "1" if vm[0] in {"OPNSENSE", "ANDROID01"} else "0"
    env.pop("ANDROID01_BRIDGE", None)
    env.pop("SONIC_RESERVED_VMIDS", None)
    env.pop("SONIC_NEW_SWITCH", None)
    env.pop("SONIC_MANAGEMENT_IP", None)
    env["SPEC"] = choice["profile"]
    return vm, row, env


def configure_switch(read=input, write=print):
    """Default is the primary OOBM switch; additional switches ask for an IP."""
    import sys
    sys.path.insert(0, str(ROOT / 'SONIC'))
    from guest_config import switch_settings
    while True:
        value = read('SONiC: 1) Standardswitch .201  2) Tilføj ny switch [1]: ').strip() or '1'
        if value == '1': return {'SONIC_PORTS': '20'}
        if value == '2':
            while True:
                try:
                    address = switch_settings(2, read('Ledig OOBM IPv4-adresse (172.20.0.x/24): ').strip())['address']
                    reserved = {'172.20.0.201'}
                    for profile in ROOT.glob('*/connections.json'):
                        host = json.loads(profile.read_text(encoding='utf-8')).get('host')
                        if host: reserved.add(host)
                    if address in reserved: raise ValueError('IP-adressen er reserveret til en standard-VM/switch.')
                    return {'SONIC_PORTS':'20', 'SONIC_NEW_SWITCH':'1', 'SONIC_MANAGEMENT_IP':address}
                except ValueError as exc:
                    write(str(exc))
        else:
            write('Vælg 1 eller 2.')


def detect_single_network(vm, lab, env, *, state_root=None, run=subprocess.run):
    """Known endpoint roles follow the primary switch's installed port plan."""
    if vm[0] in ('SONIC','GUACVM'): return
    import sys
    sys.path.insert(0, str(ROOT / 'SONIC'))
    from big_network import identity, endpoint_bridges, ENDPOINTS
    from guest_config import load_plan
    import switch_ports
    file = (state_root or SWITCH_STATE) / (identity(lab)['name']+'.json')
    if not file.exists(): return
    if vm[0] not in ENDPOINTS:
        raise ValueError('VM-rollen mangler i SONIC/port-plan.json. Vælg dens faste port/VLAN før ZTD-installation.')
    data = json.loads(file.read_text())
    guests = json.loads(run(['pvesh','get','/cluster/resources','--type','vm','--output-format','json'],
                            check=True,capture_output=True,text=True,timeout=10).stdout)
    owner = data.get('switch_vmid')
    if not any(g.get('vmid') == owner and g.get('name') == identity(lab)['vm_name'] for g in guests):
        raise ValueError('Switchens ejerskabsfil findes, men standardswitchen mangler. Ingen VM oprettet.')
    current_plan = load_plan()
    recorded_plan = data.get('port_plan')
    # Accept earlier reserved-slot plans for unrelated endpoints. Mobile roles
    # still require the complete current VLAN400 plan below.
    current_pre_ot = [dict(row) for row in current_plan]
    for row in current_pre_ot:
        if row.get('role') == 'OTSRV01':
            for key in ('role', 'nic', 'variable'): row.pop(key)
    previous_plan = [dict(row) for row in current_plan]
    for row in previous_plan:
        if row.get('vlan') == 400:
            row['vlan'] = 100
            for key in ('role','nic','variable'): row.pop(key, None)
    pre_ot_plan = [dict(row) for row in previous_plan]
    ot_port = next(row for row in pre_ot_plan if row.get('role') == 'OTSRV01')
    for key in ('role', 'nic', 'variable'): ot_port.pop(key)
    if data.get('topology') != 'single-20-v1' or data.get('ready') is not True or recorded_plan not in (current_plan, current_pre_ot, previous_plan, pre_ot_plan):
        raise ValueError('Standardswitchen har ikke den færdige 20-port/VLAN-plan. Ingen VM oprettet.')
    if env.get('CYBERLAB_MOBILE_ENABLED') == '1' and recorded_plan != current_plan:
        raise ValueError('Switch lacks VLAN400. Use a fresh lab/switch for the mobile sprint; no existing switch upgraded.')
    bridges = set(endpoint_bridges(lab, vm[0], mobile=env.get('CYBERLAB_MOBILE_ENABLED') == '1').values())
    for config in switch_ports.VM_CONFIGS.glob('*.conf'):
        for line in config.read_text().splitlines():
            if re.match(r'net[0-9]+: ', line) and switch_ports.bridge_of(line.split(': ',1)[1]) in bridges and config.stem != str(owner):
                raise ValueError('En reserveret switchport er allerede i brug: '+config.name)
    env['CYBERLAB_NETWORK_MODE'] = 'sonic'
    env['SONIC_PORTS'] = '20'


def check_lab_vm(vm, lab, env, *, root=ROOT, run=subprocess.run):
    """Require existing networks and reject a duplicate VM before any writes."""
    if type(lab) is not int or not 1 <= lab <= 16:
        raise ValueError("Labnummer skal være 1-16.")
    source = (root / vm[3]).read_text(encoding="utf-8")
    inventory = inspect_host(run=run)
    bridges = {name.replace("${LAB}", str(lab)) for name in
               re.findall(r'^\w+="(lab\$\{LAB\}_[a-z0-9]+)"', source, re.M)}
    if vm[0].startswith("SONIC"):
        bridges.add(f"lab{lab}_oobm")
    elif env.get('CYBERLAB_NETWORK_MODE') == 'sonic' and vm[0] != 'GUACVM':
        import sys
        sys.path.insert(0, str(ROOT / 'SONIC'))
        from big_network import endpoint_bridges
        bridges = {bridge for bridge in bridges if not re.fullmatch(r'lab[0-9]+_lan[0-9]+', bridge)}
        bridges.update(endpoint_bridges(lab, vm[0], mobile=env.get('CYBERLAB_MOBILE_ENABLED') == '1').values())
    if vm[0] in {"OPNSENSE", "GUACVM"}:
        bridges.add(env.get("BRIDGE", ""))
    if (vm[0] == 'OTSRV01' or (vm[0] == 'OPNSENSE' and env.get('CYBERLAB_OT_ENABLED') == '1')) and env.get('CYBERLAB_NETWORK_MODE') != 'sonic':
        # These selected installers can prepare their missing LAN3 bridge.
        bridges.discard(f'lab{lab}_lan3')
    if vm[0] == 'OPNSENSE' and env.get('CYBERLAB_MOBILE_ENABLED') == '1' and env.get('CYBERLAB_NETWORK_MODE') != 'sonic':
        bridges.discard(f'lab{lab}_lan4')
    if not bridges <= set(inventory["bridges"]):
        raise ValueError("Labbet mangler bridges: " + ", ".join(sorted(bridges - set(inventory["bridges"]))))
    storage_checks = [("LVM", "disk_storages")]
    if vm[0] != 'ANDROID01':
        storage_checks.append(("LOCAL", "snippet_storages"))
    # Android has no cloud-init snippet; its installer checks ISO storage itself.
    for key, available in storage_checks:
        if env.get(key) not in inventory[available]:
            raise ValueError("Den valgte storage er ikke tilgængelig: " + key)
    result = run(["pvesh", "get", "/cluster/resources", "--type", "vm", "--output-format", "json"],
                 check=True, capture_output=True, text=True, timeout=10)
    guests = json.loads(result.stdout)
    if not isinstance(guests, list) or any(not isinstance(guest, dict) for guest in guests):
        raise ValueError("Ugyldigt VM-inventory.")
    name = assignment(source, "BASE_NAME").replace("${LAB}", str(lab))
    for guest in guests:
        if vm[0] == 'SONIC' and env.get('SONIC_NEW_SWITCH') == '1': continue
        existing = str(guest.get("name", ""))
        if existing.lower() == name.lower() or existing.lower().startswith(name.lower() + "-"):
            raise ValueError(f"{name} findes allerede (VMID {guest.get('vmid')}). Ingen ekstra VM oprettet.")


def execute_lab_vm(vm, lab, env, *, root=ROOT, run=subprocess.run):
    """Run only per-VM preparation and the selected installer, in the foreground."""
    scripts = []
    if vm[0] == "OPNSENSE":
        scripts.append("OPNSENSE/generate_config.sh")
    elif vm[0] == "GUACVM":
        scripts.append("GUACVM/GUACVM_ip.sh")
    scripts.append(vm[3])
    prepare_lan3 = (vm[0] == 'OPNSENSE' and env.get('CYBERLAB_OT_ENABLED') == '1'
                    and env.get('CYBERLAB_NETWORK_MODE', 'ovs') == 'ovs')
    prepare_lan4 = (vm[0] == 'OPNSENSE' and env.get('CYBERLAB_MOBILE_ENABLED') == '1'
                    and env.get('CYBERLAB_NETWORK_MODE', 'ovs') == 'ovs')
    lan4_helper = root / 'MOBILE/network.py'
    lan3_helper = root / 'OT-SRV01/lan3.py'
    # Validate the complete per-VM plan before starting configuration.
    for script in scripts:
        if not (root / script).is_file():
            raise ValueError("Mangler installationsfil: " + script)
    if prepare_lan3 and not lan3_helper.is_file():
        raise ValueError('Mangler installationsfil: OT-SRV01/lan3.py')
    if prepare_lan4 and not lan4_helper.is_file():
        raise ValueError('Mangler installationsfil: MOBILE/network.py')
    (root / "LOGS").mkdir(exist_ok=True)
    for script in scripts:
        if prepare_lan3 and script == vm[3]:
            # Collect the WAN configuration first; then prepare only the
            # isolated bridge, before the installer creates net4 on it.
            run([sys.executable, str(lan3_helper), '--lab', str(lab), '--apply'],
                cwd=root, env=env, check=True)
        if prepare_lan4 and script == vm[3]:
            run([sys.executable, str(lan4_helper), 'bridge', '--lab', str(lab), '--apply'], cwd=root, env=env, check=True)
        run(["bash", str(root / script), str(lab)], cwd=root, env=env, check=True)


def install_single_vm(choice, profiles, read=input, write=print):
    try:
        vm, row, env = single_environment(choice, profiles)
        if not hasattr(os, "geteuid") or os.geteuid() != 0:
            raise ValueError("Start hovedinstalleren som root på Proxmox.")
        write(f"Single VM: {vm[2]} / {choice['profile']} | {summary(row)}")
        if vm[0].startswith("SONIC"):
            env.update(configure_switch(read, write))
            write('20 dataporte, VLAN 100/200/300/400; separat OOBM på net0.')
            write("Single VM creates only the switch/cables; connect endpoint VMs manually.")
        lab = None
        if choice.get("role") != "master":
            lab = ask_lab(read=read, write=write)
            if lab is None:
                return
            detect_single_network(vm, lab, env)
            if vm[0] == 'GUACVM' and choice.get('wireshark', False):
                helper = ROOT/'CAPTURE/host.py'
                if not helper.is_file():
                    raise ValueError('Mangler CAPTURE/host.py. Opdatér hele Git-checkoutet.')
                write('Kontrollerer eksisterende SONiC-switch og MIRROR-kabel før GuacVM-oprettelse...')
                subprocess.run([sys.executable, str(helper), 'check-guac', '--lab', str(lab)], check=True)
                env['CYBERLAB_NETWORK_MODE'] = 'sonic'
            check_lab_vm(vm, lab, env)
        if vm[0] == "MRNOBODY":
            from installer_menu import install_single_master
            install_single_master(choice["role"], environ=env, lab=lab)
            return
        execute_lab_vm(vm, lab, env)
        if vm[0] == 'ANDROID01':
            write(f'Android VM oprettet i lab{lab}; færdiggør og test Android i Proxmox Console. Se ANDROID01/README.md.')
        else:
            write(f"{vm[2]} / {choice['profile']} er installeret i lab{lab}.")
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        write(f"Single VM-installation stoppet: {exc}")
    except (EOFError, KeyboardInterrupt):
        write("Afbrudt.")
    try:
        read("Enter for at vende tilbage til menuen: ")
    except (EOFError, KeyboardInterrupt):
        pass

#!/usr/bin/env python3
"""CyberLab profiles and individual lab VMs with shared hardware settings."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import subprocess

# Tag, resource variable prefix, display name, shared installer, always included.
VMS = [
    ("OPNSENSE", "OPNSENSE", "OPNsense", "OPNSENSE/OPNSENSE_installer.sh", True),
    ("GUACVM", "GUACVM", "GUACVM", "GUACVM/GUACVM_installer.sh", True),
    ("KALI01", "KALI01", "Kali01", "KALI01/KALI01_installer.sh", True),
    ("VULNSRV01", "VULNSRV01", "VulnSrv01", "VULNSRV01/VULNSRV01_installer.sh", True),
    ("VULNSRV02", "VULNSRV02", "VulnSrv02", "VULNSRV02/VULNSRV02_installer.sh", False),
    ("KALI02", "KALI02", "Kali02", "KALI02/KALI02_installer.sh", False),
    ("APPSRV01", "APPSRV01", "AppSrv01", "APPSRV01/APPSRV01_installer.sh", False),
    ("CLIENT01", "CLIENT01", "Client01", "CLIENT01/CLIENT01_installer.sh", False),
    ("WAZUH", "WAZUH", "Wazuh (5.0 RC2)", "WAZUH/WAZUH_installer.sh", False),
    ("TPOT", "TPOT01", "T-Pot", "TPOT01/TPOT01_installer.sh", False),
    ("MRNOBODY", "MRNOBODY", "MrNobody", "MRNOBODY/mrnobody_installer.sh", False),
    ("OTSRV01", "OTSRV01", "OT-SRV01 (LAN3/OT)", "OT-SRV01/ot-srv01_install.sh", False),
]
OPTIONS = [vm[0] for vm in VMS if not vm[4]]
# Single-only components are deliberately absent from Big/Mini lab selection.
SINGLE_VMS = VMS + [
    ("SONIC", "SONIC", "SONiC switch (20 ports)", "SONIC/SONIC_installer.sh", False),
    ("ANDROID01", "ANDROID01", "Android01 (LAN4, sprint 1)", "ANDROID01/ANDROID01_installer.sh", False),
]


def android_hardware(environ=None):
    env = os.environ if environ is None else environ
    cpu = positive_integer(env.get('ANDROID01_CPU', '2'), 'ANDROID01_CPU')
    memory = positive_integer(env.get('ANDROID01_MEM', '4096'), 'ANDROID01_MEM')
    disk = env.get('ANDROID01_HDD', '32G')
    size = disk_gib(disk, 'ANDROID01_HDD')
    if not (1 <= cpu <= 32 and 2048 <= memory <= 131072 and 16 <= size <= 1024 and size == int(size)):
        raise ValueError('Android requires 1..32 vCPU, 2048..131072 MiB RAM and an integer disk size of 16..1024 GiB')
    return dict(tag='ANDROID01', name='Android01 (LAN4)', base=False, cpu=cpu,
                memory_mib=memory, disk_gib=size, disk_total=True,
                settings={'ANDROID01_CPU':str(cpu), 'ANDROID01_MEM':str(memory), 'ANDROID01_HDD':disk})


def sonic_hardware(environ=None, tag="SONIC"):
    env = os.environ if environ is None else environ
    cpu = 4  # Fixed SONiC allocation; keep menu totals and installer identical.
    memory = positive_integer(env.get("SONIC_MEM", "4096"), "SONIC_MEM")
    disk = env.get("SONIC_HDD", "16G")
    return dict(tag=tag, name="SONiC switch (20 ports)", base=False, cpu=cpu,
                memory_mib=memory, disk_gib=disk_gib(disk, "SONIC_HDD"),
                settings={"SONIC_CPU": str(cpu), "SONIC_MEM": str(memory), "SONIC_HDD": disk})


def positive_integer(value, label):
    if not re.fullmatch(r"[1-9][0-9]*", str(value)):
        raise ValueError(f"{label} skal være et positivt heltal.")
    return int(value)


def disk_gib(value, label):
    match = re.fullmatch(r"([1-9][0-9]*)([GMT])", str(value))
    if not match:
        raise ValueError(f"{label} skal være en størrelse som 32G.")
    return int(match[1]) * {"M": 1 / 1024, "G": 1, "T": 1024}[match[2]]


def assignment(source, variable):
    match = re.search(r"^" + re.escape(variable) + r"=(.*)$", source, re.M)
    if not match:
        raise ValueError(f"Mangler hardwarefeltet {variable} i VM-scriptet.")
    return match[1].split("#", 1)[0].strip().strip('"\'')


def hardware(root, profile, environ=None):
    environ = os.environ if environ is None else environ
    rows = []
    for tag, prefix, name, relative, base in VMS:
        source = (root / relative).read_text(encoding="utf-8")
        values = {}
        for kind, field in [("CPU", "CORES"), ("MEM", "RAM" if prefix == "OPNSENSE" else "MEMORY"), ("HDD", "DISK_SIZE")]:
            expression = assignment(source, field)
            match = re.fullmatch(r"\$\{" + prefix + "_" + kind + r":-([^}]+)\}", expression)
            # Only parse known declarations; never source a script or eval shell.
            if not match:
                raise ValueError(f"Kan ikke læse {relative}: {field}. Forventede en hardware-standard.")
            values[kind] = environ.get(prefix + "_" + kind) or match[1]
        cores = positive_integer(values["CPU"], prefix + "_CPU")
        memory = positive_integer(values["MEM"], prefix + "_MEM")
        sockets = 1
        if re.search(r"^SOCKETS=", source, re.M):
            sockets = positive_integer(assignment(source, "SOCKETS"), prefix + " sockets")
            if environ.get(prefix + "_CPU"):
                rule = 'if [[ -n "${' + prefix + '_CPU:-}" ]]; then SOCKETS=1; fi'
                if rule not in source:
                    raise ValueError(f"Ukendt CPU/socket-regel i {relative}.")
                sockets = 1
        rows.append(dict(tag=tag, name=name, base=base, cpu=cores * sockets,
                         memory_mib=memory, disk_gib=disk_gib(values["HDD"], prefix + "_HDD"),
                         settings={prefix + "_" + kind: values[kind] for kind in ("CPU", "MEM", "HDD")
                                   if environ.get(prefix + "_" + kind)}))
    return dict(profile=profile, rows=rows, switch_hardware=sonic_hardware(environ), android_hardware=android_hardware(environ))


def totals(rows, selected=(), labs=1, base_only=False, *, network_mode='ovs', switch_hardware=None):
    included = [r for r in rows if r["base"] or (not base_only and r["tag"] in selected)]
    if network_mode == 'sonic':
        included += [switch_hardware or sonic_hardware({})]
    return dict(cpu=sum(r["cpu"] for r in included) * labs,
                memory_mib=sum(r["memory_mib"] for r in included) * labs,
                disk_gib=sum(r["disk_gib"] for r in included) * labs,
                vms=len(included) * labs)


def fmt(value):
    return f"{value:g}"


def summary(value):
    prefix = '' if value.get('disk_total') else '+'
    return f'{value["cpu"]} vCPU | {fmt(value["memory_mib"] / 1024)} GiB RAM | {prefix}{fmt(value["disk_gib"])} GiB disk'


def validate_selection(value):
    if not isinstance(value, dict) or value.get("profile") not in ("Big", "Mini"):
        raise ValueError("Ugyldig profil fra menuen.")
    labs = value.get("labs")
    if type(labs) is not int or not 1 <= labs <= 16:
        raise ValueError("Antal labs skal være 1-16.")
    selected = value.get("components")
    if not isinstance(selected, list) or any(not isinstance(c, str) or c not in OPTIONS for c in selected):
        raise ValueError("Ugyldigt VM-tilvalg fra menuen.")
    result = dict(profile=value["profile"], labs=labs,
                  components=[tag for tag in OPTIONS if tag in selected])
    mode = value.get('network_mode', 'ovs')
    if mode not in ('ovs','sonic') or (mode == 'sonic' and value['profile'] != 'Big'):
        raise ValueError('SONiC network is available for Big only')
    if mode == 'sonic':
        result['network_mode'] = mode
    if "MRNOBODY" in selected:
        role = value.get("mrnobody_role", "standalone")
        if role not in ("standalone", "agent"):
            raise ValueError("MrNobody i Big/Mini skal være Standalone eller Slave/Agent.")
        result["mrnobody_role"] = role
    return result


def master_url(value):
    """Use the same URL grammar as the lab VM installer; bare hosts use HTTP."""
    value = value.strip()
    if "://" not in value:
        value = "http://" + value
    match = re.fullmatch(r"https?://[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?(?::([0-9]{1,5}))?(?:/[A-Za-z0-9._~%/+-]*)?", value)
    if not match or (match[1] and not 1 <= int(match[1]) <= 65535):
        raise ValueError("Angiv Master IP/værtsnavn eller HTTP/HTTPS-URL med gyldig port, uden login, query eller fragment.")
    return value


def ask_master_url(read=input, write=lambda text: print(text, file=sys.stderr, end="", flush=True)):
    while True:
        write("Indtast Master IP (x.x.x.x): ")
        value = read().strip()
        if value.lower() == "q":
            raise ValueError("Installation annulleret.")
        try:
            return master_url(value)
        except ValueError as exc:
            write(str(exc) + "\n")


class Menu:
    def __init__(self, profiles):
        self.profiles = profiles
        self.profile = "Big"
        self.labs = 1
        self.selected = set()
        self.stage = "profile"
        self.cursor = 0
        self.single_cursor = 0
        self.vm_cursor = 0
        self.single_profile = "Big"
        self.guac_wireshark = False
        self.mrnobody_role = "standalone"
        self.network_mode = 'ovs'

    def resource_total(self, rows, selected=(), labs=1, base_only=False):
        return totals(rows, selected, labs, base_only,
                      network_mode=self.network_mode if self.profile == 'Big' else 'ovs',
                      switch_hardware=self.profiles['Big'].get('switch_hardware'))

    def single_choice(self, role=None):
        choice = dict(kind="single-install", vm=SINGLE_VMS[self.vm_cursor][0],
                      profile=self.single_profile, role=role)
        if choice['vm'] == 'GUACVM':
            choice['wireshark'] = self.guac_wireshark
        return choice

    def text(self, screen, y, text, highlighted=False):
        import curses
        height, width = screen.getmaxyx()
        if 0 <= y < height - 1:
            screen.addnstr(y, 2, text, max(0, width - 4), curses.A_REVERSE if highlighted else curses.A_NORMAL)

    def draw(self, screen):
        screen.erase()
        height, width = screen.getmaxyx()
        if height < 24 or width < 76:
            self.text(screen, 0, "Terminalen skal være mindst 76 kolonner og 24 linjer.")
            self.text(screen, 2, "Udvid vinduet, eller tryk Q for at annullere.")
            screen.refresh()
            return False
        rows = self.profiles[self.profile if self.profile != "Single VM" else "Big"]["rows"]
        self.text(screen, 0, "CyberLab - " + ("Størrelse og minimumskrav" if self.stage == "profile" else "Tilvalg"))
        self.text(screen, 1, "=" * min(width - 4, 84))
        if self.stage == "profile":
            for index, profile in enumerate(("Big", "Mini", "Single VM")):
                if profile == "Single VM":
                    self.text(screen, 3 + index, "(*) Single VM" if self.profile == profile else "( ) Single VM", self.profile == profile)
                    continue
                minimum = totals(self.profiles[profile]["rows"], base_only=True)
                self.text(screen, 3 + index, f'{"(*)" if profile == self.profile else "( )"} {profile:4} Min./lab: {summary(minimum)}', profile == self.profile)
            self.text(screen, 6, f"Antal labs: {self.labs}  (+/- ændrer, 1-16)")
            self.text(screen, 8, "Basis - altid med (pr. lab)")
            self.text(screen, 9, f'{"VM":18} {"vCPU":>6} {"RAM GiB":>10} {"Disk +GiB":>11}')
            for index, row in enumerate(r for r in rows if r["base"]):
                self.text(screen, 10 + index, f'{row["name"]:18} {row["cpu"]:6} {fmt(row["memory_mib"] / 1024):>10} {fmt(row["disk_gib"]):>11}')
            self.text(screen, 16, f'Minimum, {self.labs} lab(s): {summary(totals(rows, labs=self.labs, base_only=True))}')
            self.text(screen, 18, "MrNobody i Big/Mini: vælg Standalone eller Slave/Agent.")
            self.text(screen, 19, "S: Single VM - vælg VM, Big/Mini og labnummer [1].")
            self.text(screen, 21, "Op/ned: Big/Mini/Single VM | Enter: vælg | Q/Esc: annullér")
        elif self.stage == 'network':
            self.text(screen, 3, 'Big - netværk')
            self.text(screen, 5, 'Normal OVS - nuværende fælles LAN bridges', self.network_mode == 'ovs')
            self.text(screen, 7, 'SONiC - 1 switch, 20 porte, VLAN 100/200/300', self.network_mode == 'sonic')
            switch = self.profiles['Big'].get('switch_hardware', sonic_hardware({}))
            extra = dict(cpu=switch['cpu'], memory_mib=switch['memory_mib'], disk_gib=switch['disk_gib'])
            self.text(screen, 9, 'SONiC ekstra/lab: ' + summary(extra))
            self.text(screen, 11, f'Labs: {self.labs} | Switch-VM disk er total størrelse.')
            self.text(screen, 13, 'Switch-installationen kører i tmux.')
            self.text(screen, 14, 'Optional fra: fast port forbliver tom. LAN3 klargøres.')
            self.text(screen, 16, 'Valgt minimum: ' + summary(self.resource_total(rows, labs=self.labs, base_only=True)))
            self.text(screen, 21, 'Op/ned: vælg | Enter: VM-tilvalg | B: tilbage | Q: stop')
        elif self.stage == "lab-role":
            self.text(screen, 3, f"{self.profile} - MrNobody / {self.labs} lab(s)")
            self.text(screen, 5, "Standalone - kør uden Master", self.mrnobody_role == "standalone")
            self.text(screen, 6, "Slave/Agent - forbind til Master", self.mrnobody_role == "agent")
            self.text(screen, 9, "Slave: Master IP/URL efter OPNsense- og GUACVM-IP-valg.")
            self.text(screen, 10, "Samme Master-adresse bruges til alle valgte labs.")
            self.text(screen, 21, "Op/ned: vælg | Enter: fortsæt | B: tilvalg | Q: stop")
        elif self.stage == "single":
            self.text(screen, 3, "Single VM")
            for index, vm in enumerate(SINGLE_VMS):
                self.text(screen, 5 + index, vm[2], index == self.vm_cursor)
            self.text(screen, 19, "Tilføj én VM til et eksisterende lab. Labnummer [1].")
            self.text(screen, 21, "Op/ned: vælg VM | Enter: Big/Mini | B: tilbage | Q: stop")
        elif self.stage == "single-guac-capture":
            self.text(screen, 3, "Single VM - GuacVM")
            self.text(screen, 5, "Uden Wireshark", not self.guac_wireshark)
            self.text(screen, 6, "Med Wireshark - kræver SONiC", self.guac_wireshark)
            self.text(screen, 9, "Med: genbrug labbets klargjorte SONiC MIRROR-kabel.")
            self.text(screen, 10, "Uden: ingen capture-NIC, Wireshark eller capture-services.")
            self.text(screen, 12, "Næste: Big/Mini, labnummer og GuacVM IP/gateway/DNS.")
            self.text(screen, 21, "Op/ned: vælg | Enter: fortsæt | B: VM-liste | Q: stop")
        elif self.stage == "single-size":
            vm = SINGLE_VMS[self.vm_cursor]
            self.text(screen, 3, "Single VM - " + vm[2])
            for index, profile in enumerate(("Big", "Mini")):
                row = self.profiles[profile].get("android_hardware", android_hardware({})) if vm[0] == "ANDROID01" else next(row for row in self.profiles[profile]["rows"] if row["tag"] == vm[0])
                self.text(screen, 5 + index, profile + ": " + summary(row), profile == self.single_profile)
            self.text(screen, 9, "Samme CPU, RAM og diskvariabler som Big/Mini-labbet.")
            self.text(screen, 10, "Android: tom disk + ISO; færdiggør i Proxmox Console." if vm[0] == "ANDROID01" else "Disk er udvidelse af image-disken (+GiB).")
            self.text(screen, 12, "Næste: " + ("Master / Slave / Standalone" if vm[0] == "MRNOBODY" else "labnummer [1]"))
            if vm[0] == 'GUACVM':
                self.text(screen, 14, "GuacVM: " + ("med Wireshark / eksisterende SONiC" if self.guac_wireshark else "uden Wireshark"))
            self.text(screen, 21, "Op/ned: Big/Mini | Enter: fortsæt | B: VM-liste | Q: stop")
        elif self.stage == "single-role":
            self.text(screen, 3, "Single VM - MrNobody / " + self.single_profile)
            self.text(screen, 5, "Master - opret én VM", self.single_cursor == 0)
            self.text(screen, 6, "Slave/agent - forbind til Master", self.single_cursor == 1)
            self.text(screen, 7, "Standalone - kør uden Master", self.single_cursor == 2)
            self.text(screen, 9, "Master: valgt bridge samt spørgsmål om IP, gateway og DNS.")
            self.text(screen, 10, "Slave/Standalone: statiske LAN1/LAN2/OOBM-værdier fra labbet.")
            self.text(screen, 12, "VM installeres, slukker, får snapshot og startes igen.")
            self.text(screen, 14, "Slave spørger også om Master-adresse og HTTP/HTTPS.")
            row = next(row for row in self.profiles[self.single_profile]["rows"] if row["tag"] == "MRNOBODY")
            self.text(screen, 17, summary(row))
            self.text(screen, 21, "Op/ned: vælg | Enter: fortsæt | B: tilbage | Q: stop")
        else:
            self.text(screen, 3, f"Profil: {self.profile} | Labs: {self.labs} | Net: {self.network_mode if self.profile == 'Big' else 'ovs'}")
            self.text(screen, 5, f'{"Tilvalg (pr. lab)":22} {"vCPU":>6} {"RAM GiB":>10} {"Disk +GiB":>11}')
            for index, row in enumerate(r for r in rows if not r["base"]):
                marker = "[x]" if row["tag"] in self.selected else "[ ]"
                self.text(screen, 6 + index, f'{marker} {row["name"]:18} {row["cpu"]:6} {fmt(row["memory_mib"] / 1024):>10} {fmt(row["disk_gib"]):>11}', index == self.cursor)
            base = self.resource_total(rows, base_only=True)
            all_one = self.resource_total(rows, self.selected)
            extra = {key: all_one[key] - base[key] for key in base}
            self.text(screen, 15, "Basis/lab:   " + summary(base))
            self.text(screen, 16, "Tilvalg/lab: " + summary(extra))
            total = self.resource_total(rows, self.selected, self.labs)
            self.text(screen, 18, f'I alt, {total["vms"]} VM: {summary(total)}', True)
            self.text(screen, 20, "MrNobody: næste trin vælger Standalone eller Slave/Agent.")
            self.text(screen, 21, "Op/ned: flyt | Space: vælg | B: tilbage | Enter: fortsæt | Q: stop")
        self.text(screen, 22, "vCPU=kerner x sockets | Disk=udvidelse | Ekskl. Proxmox/image")
        screen.refresh()
        return True

    def handle(self, key):
        import curses
        if key in (27, ord("q"), ord("Q")):
            return "cancel"
        if self.stage == "profile":
            if key in (curses.KEY_UP, curses.KEY_DOWN, ord(" ")):
                choices = ("Big", "Mini", "Single VM")
                step = -1 if key == curses.KEY_UP else 1
                self.profile = choices[(choices.index(self.profile) + step) % len(choices)]
            elif key in (ord("+"), ord("="), curses.KEY_RIGHT):
                self.labs = min(16, self.labs + 1)
            elif key in (ord("-"), curses.KEY_LEFT):
                self.labs = max(1, self.labs - 1)
            elif key in (ord("s"), ord("S")):
                self.profile = "Single VM"
                self.stage = "single"
            elif key in (10, 13, curses.KEY_ENTER):
                self.stage = 'single' if self.profile == 'Single VM' else ('network' if self.profile == 'Big' else 'options')
        elif self.stage == 'network':
            if key in (curses.KEY_UP, curses.KEY_DOWN, ord(' ')):
                self.network_mode = 'sonic' if self.network_mode == 'ovs' else 'ovs'
            elif key in (ord('b'), ord('B'), curses.KEY_LEFT):
                self.stage = 'profile'
            elif key in (10,13,curses.KEY_ENTER):
                self.stage = 'options'
        elif self.stage == "lab-role":
            if key in (curses.KEY_UP, curses.KEY_DOWN, ord(" ")):
                self.mrnobody_role = "agent" if self.mrnobody_role == "standalone" else "standalone"
            elif key in (ord("b"), ord("B"), curses.KEY_LEFT):
                self.stage = "options"
            elif key in (10, 13, curses.KEY_ENTER):
                return "accept"
        elif self.stage == "single":
            if key in (curses.KEY_UP, curses.KEY_DOWN):
                self.vm_cursor = (self.vm_cursor + (-1 if key == curses.KEY_UP else 1)) % len(SINGLE_VMS)
            elif key in (ord("b"), ord("B"), curses.KEY_LEFT):
                self.stage = 'profile'
            elif key in (10, 13, curses.KEY_ENTER):
                if SINGLE_VMS[self.vm_cursor][0].startswith("SONIC"):
                    self.single_profile = "Big"
                    return self.single_choice()
                if SINGLE_VMS[self.vm_cursor][0] == 'GUACVM':
                    self.guac_wireshark = False
                    self.stage = 'single-guac-capture'
                else:
                    self.stage = "single-size"
        elif self.stage == 'single-guac-capture':
            if key in (curses.KEY_UP, curses.KEY_DOWN, ord(' ')):
                self.guac_wireshark = not self.guac_wireshark
            elif key in (ord('b'), ord('B'), curses.KEY_LEFT):
                self.stage = 'single'
            elif key in (10, 13, curses.KEY_ENTER):
                self.stage = 'single-size'
        elif self.stage == "single-size":
            if key in (curses.KEY_UP, curses.KEY_DOWN, ord(" ")):
                self.single_profile = "Mini" if self.single_profile == "Big" else "Big"
            elif key in (ord("b"), ord("B"), curses.KEY_LEFT):
                self.stage = 'single-guac-capture' if SINGLE_VMS[self.vm_cursor][0] == 'GUACVM' else 'single'
            elif key in (10, 13, curses.KEY_ENTER):
                if SINGLE_VMS[self.vm_cursor][0] == "MRNOBODY":
                    self.stage = "single-role"
                else:
                    return self.single_choice()
        elif self.stage == "single-role":
            if key in (curses.KEY_UP, curses.KEY_DOWN):
                self.single_cursor = (self.single_cursor + (-1 if key == curses.KEY_UP else 1)) % 3
            elif key in (ord("b"), ord("B"), curses.KEY_LEFT):
                self.stage = "single-size"
            elif key in (10, 13, curses.KEY_ENTER):
                return self.single_choice(("master", "agent", "standalone")[self.single_cursor])
        else:
            if key == curses.KEY_UP:
                self.cursor = (self.cursor - 1) % len(OPTIONS)
            elif key == curses.KEY_DOWN:
                self.cursor = (self.cursor + 1) % len(OPTIONS)
            elif key == ord(" "):
                tag = OPTIONS[self.cursor]
                self.selected.symmetric_difference_update({tag})
            elif key in (ord("b"), ord("B"), curses.KEY_LEFT):
                self.stage = 'network' if self.profile == 'Big' else 'profile'
            elif key in (10, 13, curses.KEY_ENTER):
                if "MRNOBODY" in self.selected:
                    self.stage = "lab-role"
                else:
                    return "accept"
        return None

    def run(self, screen):
        import curses
        try:
            curses.curs_set(0)
        except curses.error:
            pass
        screen.keypad(True)
        while True:
            ready = self.draw(screen)
            key = screen.getch()
            if not ready and key not in (27, ord("q"), ord("Q")):
                continue
            action = self.handle(key)
            if action == "cancel":
                return None
            if isinstance(action, dict) and action.get("kind") == "single-install":
                return action
            if action == "accept":
                return validate_selection(dict(profile=self.profile, labs=self.labs,
                                               network_mode=self.network_mode if self.profile == 'Big' else 'ovs',
                                               mrnobody_role=self.mrnobody_role,
                                               components=[c for c in OPTIONS if c in self.selected]))


def single_menu_plan(role, read=input, write=print, *, lab=None, environ=None):
    """Master asks for networking; lab roles reuse the shared static defaults."""
    from MRNOBODY.single_vm_host import inspect_host, check_host_plan
    from MRNOBODY.single_vm_plan import validate_plan, hardware_defaults, lab_network_defaults
    if role not in {"master", "agent", "standalone"}:
        raise ValueError("Ukendt Single VM-rolle.")
    environ = os.environ if environ is None else environ
    inventory = inspect_host()
    network_mode = environ.get('CYBERLAB_NETWORK_MODE','ovs') if role != 'master' else 'ovs'
    bridge, disk, snippets = (environ.get(key, "") for key in ("BRIDGE", "LVM", "LOCAL"))
    if (role == "master" and bridge not in inventory["bridges"]) or disk not in inventory["disk_storages"] or snippets not in inventory["snippet_storages"]:
        raise ValueError("De oprindelige bridge/storage-valg er ikke tilgængelige. Kontrollér hovedinstallerens valg og snippets-understøttelse.")
    used = set(inventory["vmids"])
    write("Installer MrNobody " + {"master":"Master", "agent":"slave/agent", "standalone":"standalone"}[role])
    write(f"Storage: {disk}")
    if role == "master":
        write(f"Bridge: {bridge}")
    labs = []
    if role != "master":
        labs = sorted({int(match[1]) for name in inventory["bridges"]
                       if (match := re.fullmatch(r"lab([1-9][0-9]*)_oobm", name))
                       and all(lab_network_defaults(int(match[1]), network_mode=network_mode)[key] in inventory["bridges"]
                               for key in ("bridge", "bridge1", "bridge2"))})
        if not labs:
            raise ValueError("Ingen komplette lab-netværk med LAN1/LAN2/OOBM. Opret labbet først.")
    write("Q annullerer.")
    while True:
        try:
            answers = []
            lab_fields = {}
            if role == "master":
                value = read("Master VMID (100-999999999): ").strip()
                if value.lower() == "q":
                    return None
                if not re.fullmatch(r"[0-9]{3,9}", value) or not 100 <= int(value) <= 999_999_999:
                    raise ValueError("VMID skal være et heltal mellem 100 og 999999999.")
                vmid = int(value)
                if vmid in used:
                    raise ValueError(f"VMID {vmid} er allerede i brug i clusteret. Vælg et andet.")
                for label in ("IP-adresse/subnet (fx 192.0.2.10/24)", "Gateway (tom er tilladt)", "DNS (IPv4)"):
                    value = read(label + ": ").strip()
                    if value.lower() == "q":
                        return None
                    answers.append(value)
            else:
                if lab is None:
                    from single_vm_install import ask_lab
                    lab = ask_lab(read=read, write=write)
                    if lab is None:
                        return None
                if lab not in labs:
                    raise ValueError("Det valgte lab mangler LAN1/LAN2/OOBM-bridges.")
                vmid = next((value for value in range(lab * 1000, (lab + 1) * 1000) if value not in used), None)
                network = lab_network_defaults(lab, network_mode=network_mode)
                lab_fields = dict(lab=lab)
                if network_mode == 'sonic': lab_fields['network_mode'] = 'sonic'
                bridge = network["bridge"]
                answers = [network[key] for key in ("ipv4", "gateway", "dns")]
                write(f"Lab {lab}: LAN1 {network['ipv4']}, LAN2 {network['ipv4_2']}, OOBM {network['ipv4_1']}")
                write(f"VMID: {vmid}")
            if vmid is None:
                raise ValueError("Intet ledigt VMID i det valgte interval.")
            master_url, lab_http = "", role == "master"
            if role == "agent":
                host = read("Master IP/værtsnavn (valgfri :port): ").strip()
                if host.lower() == "q":
                    return None
                if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?(?::[0-9]{1,5})?", host):
                    raise ValueError("Angiv kun Master IP/værtsnavn og valgfri port, uden protokol eller sti.")
                master_url, lab_http = "http://" + host, True
                write("Master/Slave bruger HTTP på labnettet. Agentnøglen sendes ukrypteret; websiden bruger fortsat HTTPS.")
            plan = validate_plan(dict(role=role, vmid=vmid, name=f"lab{lab}-MrNobody" if lab_fields else "mrnobody-" + role,
                                      bridge=bridge, ipv4=answers[0], gateway=answers[1], dns=answers[2],
                                      disk_storage=disk, snippet_storage=snippets, master_url=master_url, lab_http=lab_http, **lab_fields, **hardware_defaults(environ=environ)))
            plan["host_check"] = check_host_plan(plan, inventory)
            return plan
        except ValueError as exc:
            write(f"Ugyldigt valg: {exc}")
            if role != "master":
                lab = None


def master_menu_plan(read=input, write=print, **kwargs):
    return single_menu_plan("master", read=read, write=write, **kwargs)


def install_single_master(role="master", *, environ=None, lab=None):
    """Create, verify, snapshot and start Master with inherited settings."""
    import tempfile
    from urllib.parse import urlsplit
    from MRNOBODY.single_vm_create import create_vm
    from MRNOBODY.single_vm_boot import verify_boot
    result = None
    try:
        image_url = (os.environ if environ is None else environ).get("LINUX_IMG", "")
        if urlsplit(image_url).scheme not in {"http", "https"} or not urlsplit(image_url).netloc:
            raise ValueError("Ubuntu-image mangler. Start via hovedinstalleren.")
        if role == "master":
            plan = master_menu_plan() if environ is None else master_menu_plan(environ=environ)
        else:
            plan = single_menu_plan(role, lab=lab, environ=environ)
        if plan is None:
            return
        with tempfile.TemporaryDirectory(prefix="mrnobody-single-") as temporary:
            image = Path(temporary) / "ubuntu-cloud.img"
            print("Henter den allerede valgte Ubuntu-image...")
            subprocess.run(["curl", "--fail", "--location", "--proto", "=http,https",
                            "--proto-redir", "=http,https", "--output", str(image), image_url],
                           check=True, timeout=1200)
            result = create_vm(plan, image)
        verify_boot(result["vmid"], result["instance_id"])
        print("VM'en har slukket, og First_snapshot er oprettet. Starter VM...")
        subprocess.run(["qm", "start", str(result["vmid"])], check=True, timeout=120)
        print(f"MrNobody {role} VM {result['vmid']} er startet: https://{plan['ipv4'].split('/')[0]}")
        if role == "agent":
            print("Master-adressen er gemt til lab HTTP. Slave opretter automatisk sin identitet og registrerer sig hos Master; den prøver igen, hvis Master er offline.")

    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f"Single VM-installation stoppet: {exc}. Eventuel VM bevares; ingen automatisk sletning.")
    except (EOFError, KeyboardInterrupt):
        print("Afbrudt.")
    if result is not None:
        print(f"VMID: {result['vmid']} | Instance-ID: {result['instance_id']}")
    try:
        input("Enter for at vende tilbage til menuen: ")
    except (EOFError, KeyboardInterrupt):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    resources = commands.add_parser("resources")
    resources.add_argument("profile", choices=["Big", "Mini"])
    resources.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    choose = commands.add_parser("choose")
    choose.add_argument("--profiles", type=Path, required=True)
    choose.add_argument("--output", type=Path, required=True)
    preview = commands.add_parser("single-preview", help="Plan Single VM uden deployment")
    preview.add_argument("--offline", action="store_true", help="Valider kun input uden værtskontrol")
    selection = commands.add_parser("selection")
    selection.add_argument("file", type=Path)
    network = commands.add_parser('network-mode')
    network.add_argument('file', type=Path)
    master = commands.add_parser("master-url")
    master.add_argument("value", nargs="?")
    args = parser.parse_args()
    if args.command == "resources":
        print(json.dumps(hardware(args.root, args.profile)))
    elif args.command == "single-preview":
        from MRNOBODY.single_vm_plan import interactive_preview
        interactive_preview(default_bridge=os.environ.get("BRIDGE", ""), offline=args.offline)
    elif args.command == "master-url":
        print(master_url(args.value) if args.value is not None else ask_master_url())
    elif args.command == 'network-mode':
        print(validate_selection(json.loads(args.file.read_text())).get('network_mode', 'ovs'))
    elif args.command == "selection":
        result = validate_selection(json.loads(args.file.read_text()))
        print("\n".join([result["profile"], str(result["labs"]),
                         result.get("mrnobody_role", "standalone"), *result["components"]]))
    else:
        import curses
        profiles = {entry["profile"]: entry for entry in
                    (json.loads(line) for line in args.profiles.read_text().splitlines() if line)}
        if set(profiles) != {"Big", "Mini"}:
            raise ValueError("Menuen mangler Big/Mini-hardwareværdier.")
        try:
            view = Menu(profiles)
            while True:
                result = curses.wrapper(view.run)
                if isinstance(result, dict) and result.get("kind") == "single-install":
                    from single_vm_install import install_single_vm
                    install_single_vm(result, profiles)
                    continue
                if isinstance(result, str) and result in {"single-install", "single-install-agent", "single-install-standalone"}:
                    if result == "single-install":
                        install_single_master()
                    else:
                        install_single_master(role="agent" if result == "single-install-agent" else "standalone")
                    continue
                if result != "single-preview":
                    break
                from MRNOBODY.single_vm_plan import interactive_preview
                interactive_preview(default_bridge=os.environ.get("BRIDGE", ""))
        except curses.error as exc:
            raise ValueError("Kan ikke åbne menuen. Brug en interaktiv terminal med TERM sat.") from exc
        if result is None:
            return 130
        args.output.write_text(json.dumps(result) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError, EOFError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        raise SystemExit(1)
    except KeyboardInterrupt:
        raise SystemExit(130)

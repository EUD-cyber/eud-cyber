# SONiC PoC: one switch, 20 access ports

Big -> SONiC installs **one switch per lab**, with 20 data NICs, access VLANs
100 (LAN1), 200 (LAN2), 300 (LAN3) and reserved 400 (LAN4/mobile), plus separate OOBM management on net0/eth0.
Normal OVS remains available. Mini keeps Normal OVS. At defaults this adds
A fixed 4 vCPU, default 4 GiB RAM and a 16 GiB total switch disk per lab. All switch image/VM/
serial bootstrap work runs inside the existing tmux worker before endpoint VMs.
OPNsense WAN, Guacamole and optional MrNobody Master prompts remain interactive
before that worker starts. OPNsense still uses the foreground console import.

## Capture setup ownership

The primary SONiC installer prepares its MIRROR NIC/cable through the shared
Proxmox helper `CAPTURE/host.py`. After the switch boots, it runs the switch-only
`install-control` step using `SONIC/capture_provision.py`: restricted capture
helper, forced-command SSH public key and trusted serial host-key pinning.
Only then is the switch marked ready. This needs no GuacVM and starts no source
mirroring. Extra Single switches remain outside the primary capture setup.

GuacVM installation only attaches its own capture NIC to the existing cable and
installs Wireshark/frontend plus existing credentials. It does not configure or
log into the switch during installation. A Proxmox service maintains the fixed
monitor transport and VM attachment inventory. See [capture setup](../CAPTURE/README.md)
for the separate one-time switch upgrade on existing labs.

## Shared port plan and later VM installations

During a full Big → SONiC installation, the chosen VM list is passed explicitly
to the switch bootstrap. Assigned ports receive initial descriptions such as
`KALI01 / net0` or `WAZUH / net0`. OPNsense and MrNobody receive one description
per planned data NIC. Unselected optional VMs and spare ports keep empty
descriptions; VLAN membership and fixed cable assignments stay the same.
Descriptions indicate the intended installation, not proof that a VM has already
been created. Packet Capture displays the actual Proxmox attachment separately.

A Single SONiC installation does not inherit the full-install selection and
leaves data descriptions empty. These initial labels are written only during
new switch provisioning, never continuously reapplied over student edits.

To set a description manually on the switch:

```bash
sudo sonic-db-cli CONFIG_DB HSET 'PORT|Ethernet4' description 'KALI01'
sudo config save -y
show interfaces description Ethernet4
```

Use **Opdater porte** in Packet Capture to read the new description. To clear it,
use `sudo sonic-db-cli CONFIG_DB HDEL 'PORT|Ethernet4' description`, then save.

`port-plan.json` is the authoritative role/NIC/bridge-variable/port/VLAN map.
Host wiring and guest VLAN membership both read it. `connections.json` only
describes Guacamole SSH/VNC/RDP/web access; it does not select a cable or VLAN.
A bridge variable describes the corresponding NIC in that role's installer.
Adding a ZTD VM type requires a catalog/installer entry, an unused role/NIC slot
in this plan, and the shared SONiC network hook in its installer. Keep the NIC
number in the plan consistent with that installer. A port-plan change requires
a freshly provisioned switch; do not silently apply a changed plan to live labs.

| Switch NIC / port | SONiC interface | Proxmox cable (lab1) | Access VLAN | Fixed endpoint |
|---|---|---|---|---|
| 1 | Ethernet0 | SW_LAN1_Eth0 | 100 | OPNSENSE net0 |
| 2 | Ethernet4 | SW_LAN1_Eth4 | 100 | KALI01 net0 |
| 3 | Ethernet8 | SW_LAN1_Eth8 | 100 | VULNSRV01 net0 |
| 4 | Ethernet12 | SW_LAN1_Eth12 | 100 | KALI02 net0 |
| 5 | Ethernet16 | SW_LAN1_Eth16 | 100 | CLIENT01 net0 |
| 6 | Ethernet20 | SW_LAN1_Eth20 | 100 | TPOT net0 |
| 7 | Ethernet24 | SW_LAN1_Eth24 | 100 | MRNOBODY net0 |
| 8 | Ethernet28 | SW_LAN1_Eth28 | 200 | OPNSENSE net2 |
| 9 | Ethernet32 | SW_LAN1_Eth32 | 200 | WAZUH net0 |
| 10 | Ethernet36 | SW_LAN1_Eth36 | 200 | VULNSRV02 net0 |
| 11 | Ethernet40 | SW_LAN1_Eth40 | 200 | APPSRV01 net0 |
| 12 | Ethernet44 | SW_LAN1_Eth44 | 200 | MRNOBODY net2 |
| 13 | Ethernet48 | SW_LAN1_Eth48 | 300 | OPNSENSE net4 |
| 14 | Ethernet52 | SW_LAN1_Eth52 | 400 | OPNSENSE net5 (mobile foundation enabled) |
| 15 | Ethernet56 | SW_LAN1_Eth56 | 400 | ANDROID01 net0 (Single sprint 1) |
| 16 | Ethernet60 | SW_LAN1_Eth60 | 100 | Student / spare |
| 17 | Ethernet64 | SW_LAN1_Eth64 | 200 | Student / spare |
| 18 | Ethernet68 | SW_LAN1_Eth68 | 200 | Student / spare |
| 19 | Ethernet72 | SW_LAN1_Eth72 | 300 | OTSRV01 net0 (OT-SRV01) |
| 20 | Ethernet76 | SW_LAN1_Eth76 | 300 | Student / spare |

OPNsense keeps net0 for LAN1, net2 for LAN2, and net3 for OOBM. New net4 provides
LAN3 at 192.168.3.1/24. WAN stays net1/vtnet1 on the chosen external bridge.
Existing endpoint NIC numbers, LAN addresses and OOBM attachments are preserved.
Kali02 has one LAN NIC (net0) and its existing OOBM NIC; no duplicate LAN NIC.
The switch provides L2 forwarding only; OPNsense provides inter-VLAN routing.
There are no VLAN_INTERFACE addresses on the switch. All unused factory logical
ports beyond Ethernet76 are administratively down.

An omitted optional VM leaves its slot reserved. Installing a known VM later via
Single VM detects the primary switch's saved `single-20-v1` topology and connects
the new VM to its reserved cable. Missing/incomplete/outdated switch state or an
occupied reserved cable stops that install; it does not fall back to flat OVS.
With no switch ownership record, Single VM retains the normal OVS behavior.
Creating a switch does not move any existing endpoint VM.

## Student-created VMs

For a VM created manually in Proxmox, choose one of the four spare cables in
the table for the desired VLAN. Leave Proxmox's VLAN Tag empty: the switch adds
untagged ingress traffic to the access VLAN. One endpoint NIC per cable; never
attach several endpoints to one cable or move the OOBM NIC. Configure the guest's
IP/subnet and matching OPNsense gateway (192.168.1.1, 192.168.2.1 or 192.168.3.1).
A spare port is not a preconfigured mirror destination. The primary switch has
a separate reserved Ethernet80/MIRROR cable for the optional GuacVM Packet
Capture feature; see the [capture guide](../CAPTURE/README.md).

## Single VM: default or additional switch

Choose **Single VM -> SONiC switch (20 ports)**. The default choice creates the
primary switch at **172.20.0.201/24**, with the same VLAN plan as Big. Alternatively
choose **Add new switch** and enter a free 172.20.0.x OOBM host address. Known
standard VM addresses, .0/.1/.2/.255 and the primary .201 address are rejected.
The installer chooses an unused switch number/name and a free cluster VMID in
x901..x999 (lab1: 1901..1999). Both choices create 20 empty data cables and leave
existing endpoints alone. Additional switches use their own 100/200/300/400 access
VLANs; inter-switch links/trunks must be connected and configured manually.

Primary lab1 names remain `lab1-sonicsw01`, `SW-LAN1` and `SW_LAN1_EthN` for
compatibility. Additional switches use SW_LAN2, SW_LAN3, etc.; those numbers now
identify switch instances, not LAN/VLAN numbers. Lab2..16 use short cable prefixes
such as L2_SW1 so all Linux interface names stay within 15 characters. Every
switch net0 connects to labN_oobm. All 20 data cables map net1..net20 to
Ethernet0,4,...76; net0 is never a data port.

Default SSH: `admin` / `YourPaSsWoRd` (case sensitive), port 22. Big/SONiC adds
the primary SSH profile to fresh Guacamole installations. For an extra switch
added after Guacamole already exists, add an SSH connection in frontend Settings
using its chosen OOBM address and these credentials.

## Images, progress and retries

The installer pins Azure VS build **1293322**, branch 202605, revision
`5febf156d1251b717ffe5add13f9fd37ed045151`, version
`202605.1293322-5febf156d`. Platform: x86_64-kvm_x86_64-r0, Force10-S6000, ASIC vs.
The VS image exposes 32 logical ports; this PoC connects 20. Native ZTP is not
available in this image: the Proxmox installer bootstraps through serial instead.

One verified image cache is reused for every switch; each VM has its own disk.
`SONIC_IMAGE` may specify a local image or HTTPS source of the same build;
`SONIC_IMAGE_SHA256` verifies the input. The cache and SHA-256 receipt are under
/var/lib/cyberlab-switches/images. Cached corruption stops reuse. No mutable
latest-build URL is used. Provisioning checks the guest version and platform.

Download progress reports every five seconds. Transport/transient HTTP failures
retry up to five times, with 5/10/20/30-second delays and refreshed Azure URLs.
Resume requires a strong ETag and validated range response; otherwise restart.
Permanent HTTP errors and invalid ranges stop. Partial files are removed on exit;
separate runs reuse completed verified images only. Disk/boot operations show
elapsed heartbeat; it does not guarantee underlying progress. Changes apply to
new installer processes, not a process already running.

### Reload lock during first boot

Serial login and ConfigDB can become available while another SONiC startup
operation still holds `/etc/sonic/reload.lock`. Upstream's `config reload -y`
uses a nonblocking lock before its normal system/SwSS readiness checks. The
bootstrap retries the exact `Failed to acquire lock on /etc/sonic/reload.lock`
refusal (with or without a final period), as well as the existing boot guards,
every five seconds within the same 300-second readiness budget. Other reload
failures stop immediately. It never uses force/bypass-lock or deletes the lock.

If the wait expires, the VM remains available for inspection. Inside that SONiC
VM, collect:

```bash
sudo lslocks -o PID,COMMAND,PATH | grep '/etc/sonic/reload.lock'
sudo systemctl list-jobs --no-pager
sudo tail -n 80 /var/lib/cyberlab/bootstrap.log
```

No matching `lslocks` row means the lock is not currently reported as held; it
does not identify the earlier owner. File existence alone is not evidence of an
active lock. Do not remove the file or bypass the lock to force parallel reloads.
Updating the host checkout affects the next transferred bootstrap script, not
an already failed/running guest. Fresh Big installation still rejects existing
lab VMs; it does not automatically resume a partially installed lab.

## VS forwarding performance and GRO

A lab download improved from roughly 40-100 KB/s to a sustained approximately
3 MB/s after disabling generic receive offload on the underlying SONiC data
interfaces. A similar workaround is reported in the project's
[SONiC VS performance thread](https://groups.google.com/g/sonicproject/c/d4NZG6LQHUc).
Subsequent lab downloads reached approximately 14.5 MB/s with E1000E/GRO off,
compared with 13-15 MB/s for VMXNET3/GRO off and approximately 88 MB/s when
bypassing SONiC through the ordinary OVS network. These are troubleshooting
observations, not a throughput guarantee or a controlled NIC benchmark; the
VMXNET3 test also changed SONiC MTU to 1500.

New switch VMs use **E1000E for net0 and all 20 data NICs**, with SONiC port MTU
explicitly set to **9100**. This applies to Big and both default/additional
Single VM switches. The host OVS cables keep their existing MTU; no VirtIO
`mtu` or `queues` options are added. Existing switch NICs, MACs and endpoint NIC
models are not converted by the cable helper. Use a fresh installation for the
new defaults.

Fresh installations disable and verify GRO on **eth1..eth20** (the underlying
Linux interfaces), not Ethernet0..Ethernet76. Management eth0 is excluded. The
enabled `cyberlab-sonic-gro.service` reapplies it at every guest boot; its
`--offloads-only` mode does not rewrite VLANs, IPs or switch configuration.
Inspect failures with:

```bash
sudo systemctl status cyberlab-sonic-gro.service
sudo journalctl -u cyberlab-sonic-gro.service --no-pager -n 50
sudo ethtool -k eth8 | grep generic-receive-offload
sudo ethtool -k eth9 | grep generic-receive-offload
```

The feature must report `off`. To apply persistence to an existing **20-port**
lab, update `/var/lib/cyberlab/guest-config.py` from this repository and run
`sudo python3 /var/lib/cyberlab/guest-config.py --install-gro-service`.
Do not run the full VLAN bootstrap to apply this workaround to a configured lab.
Existing manual ethtool changes are not automatically persistent.

SONiC CPU allocation is fixed at 4 vCPU for new Single and Big installations; SONIC_CPU does not override it. The default RAM remains 4 GiB. The
VirtIO experiment encountered a hard 1500-byte device MTU limit and failed port
initialization with the 9100-byte SONiC configuration. Raising only the VM NIC
MTU was rejected by Proxmox while its bridge remained at 1500. VirtIO therefore
is not an installer option in this PoC. When manually testing NIC models,
preserve MAC/bridge/options and verify the eth0/ethN-to-Ethernet mapping after
boot. A changed model can reset offload settings. Reboot persistence needs real-lab
acceptance; automated tests check target interfaces, verification and boot unit.

## Ownership, fresh deployments and acceptance

Fresh Big rejects existing lab VMs; it does not resume a partly installed lab.
After removing the VMs, matching unused owned cables can be reused/recreated.
Legacy ordinal cable definitions can migrate after validation. Persistent network
configuration and state are backed up first. Missing OVS metadata after ifreload
is restored only with a matching ownership record and unchanged persistent
stanza. Occupied owner IDs, VM/snapshot references, live ports, edited definitions
and foreign ownership stop preparation. No VM is deleted automatically.
Existing three-switch labs are not rewired automatically: use a fresh deployment
for this one-switch plan. Unselected old switches/cables are not deleted.

The manual cleanup helper is restricted to owned VM1901/SW_LAN1; review its
output first and do not use it as whole-lab cleanup:

```bash
python3 INSTALLFILES/SONIC/cleanup.py
python3 INSTALLFILES/SONIC/cleanup.py --apply
```

Close competing GUI/serial consoles while bootstrap runs. Inspect
/var/lib/cyberlab/bootstrap.log in the guest on failure. Startup retries wait for
ConfigDB/SwSS readiness rather than forcing reload. Tests simulate host and serial
operations; this topology still requires fresh real-lab acceptance: same-VLAN
ping, cross-VLAN isolation/routing through OPNsense, later optional VM placement,
extra switch SSH, and persistence after switch/host reboot.

## CLI help

```bash
show interfaces status
show vlan brief
sudo config vlan member del 100 Ethernet52
sudo config vlan member add -u 200 Ethernet52
sudo config save -y
```

That example moves a spare port to VLAN 200. Its static plan still documents the
installation default; record manual changes for students. For VLAN/trunk/routed
commands inspect `config --help` on the installed build before applying changes.
The Guacamole Documentation -> SONiC page includes the full port table, spare
cables, management instructions and CLI help.

## Upstream attribution and licenses

SONiC is open-source software from the SONiC community. Upstream sonic-buildimage
uses Apache License 2.0; the downloaded VS image also includes components with
their own licenses. Educational use is permitted subject to the applicable
terms. Preserve license/copyright notices and meet the component-specific
obligations when redistributing images or modified copies. See the repository's
[third-party notices](../../THIRD-PARTY-NOTICES.md) for upstream links, attribution
and redistribution guidance. CyberLab is an independent integration.

## Mobile sprint 1: VLAN400

New switch plans reserve ports 14/15 for the LAN4 firewall and Android cable.
The other fixed endpoint ports and MIRROR Ethernet80 stay unchanged. These are
untagged access ports; leave the Proxmox endpoint VLAN Tag empty. Android is
Single VM only pending live acceptance; see the [mobile setup guide](../ANDROID01/README.md).
A previous switch plan remains valid for unrelated Single endpoints, but
mobile provisioning rejects it rather than changing two live ports. Use a
fresh switch/lab for the mobile sprint.

# SONiC Single VM switches and port cables

`switch_ports.py` creates one persistent Open vSwitch bridge per virtual switch
cable on a Proxmox host. Each bridge joins one SONiC data NIC to at most one
endpoint VM NIC. Traffic between cables must be forwarded by SONiC.

The standalone `switch_ports.py` remains a manual wiring helper. The new Single
VM installer wraps it with VM creation and serial bootstrap, without native ZTP. The tested VM image reports platform `x86_64-kvm_x86_64-r0`, ASIC `vs`,
HwSKU `Force10-S6000`, build family `202605.1293322-5febf156d`. Its native ZTP
command reports unavailable. Management at `172.20.0.201/24` and SSH through
Guacamole were verified in lab 1. The user subsequently confirmed ICMP between
Kali01 and OPNsense through Ethernet0/Ethernet4 after both were placed untagged in
VLAN 101. Rename migration, reboot persistence and mirroring still require lab acceptance.

## Single VM test through install.sh

Start the normal `install.sh`, select **Single VM -> SONiC LAN1 / LAN2 / LAN3**,
and choose the existing lab (1..16). Single VM supports all three switches;
automatic endpoint wiring is enabled only for Big -> SONiC. It requires
an existing `labN_oobm` OVS bridge and a free VMID in the lab's **x901..x999** interval (1901..1999 for lab1). The first free
cluster-wide ID is selected (1901 first); it is checked again after download.
Role/name/management IP are independent of VMID. A valid retained cable ownership
record reuses its own ID only if free, rather than adopting another owner's cables.
A duplicate switch name or occupied retained owner ID stops installation.

| Single VM entry | VM name | Cable prefix | Management IP | Access VLAN |
| --- | --- | --- | --- | --- |
| SONiC LAN1 | lab1-sonicsw01 | SW_LAN1_Eth | 172.20.0.201/24 | 100 |
| SONiC LAN2 | lab1-sonicsw02 | SW_LAN2_Eth | 172.20.0.202/24 | 200 |
| SONiC LAN3 | lab1-sonicsw03 | SW_LAN3_Eth | 172.20.0.203/24 | 300 |

**Single VM only creates the selected switch and its cables. Connect endpoint VM
NICs manually. It does not create/configure an OPNsense LAN3 interface, move any
existing VM or automatically attach an optional VM.** A flat `lab1_lan3` bridge
is not required to create SW_LAN3; only the shared OOBM bridge is required.

The installer downloads Azure VS build **1293322**, branch **202605**, commit
`5febf156d1251b717ffe5add13f9fd37ed045151`. It resolves the artifact using the
Azure DevOps API directly, avoiding the unreliable sonic-build web redirect.
Each selected switch gets 2 vCPU, 4 GiB RAM, 16 GiB total disk,
serial console, management `net0` and eight data NICs/cables by default.
Resource overrides are `SONIC_CPU`, `SONIC_MEM`, `SONIC_HDD`; `SONIC_PORTS` accepts
1..31. The Force10-S6000 image exposes 32 logical ports; extra ports without a
virtual NIC remain disconnected. All 32 logical data ports are configured as
untagged access members of the selected **VLAN 100 / 200 / 300**, without routed IPs, BGP neighbours or
the factory loopback. Platform/QoS tables are retained. OOBM is separate on
`eth0`, using the corresponding **172.20.0.201 / .202 / .203**, SSH `admin` / `YourPaSsWoRd`, with no default gateway.
No existing endpoint VM is moved to the new cables.

A host-side serial bootstrap replaces native ZTP (unavailable in this image).
It checks the exact guest build/HwSKU before configuration, saves the factory
configuration under `/var/lib/cyberlab/factory-config.json`, reloads/saves the
new configuration and checks access membership, management IP and local SSH TCP
readiness. Guest bootstrap output is in `/var/lib/cyberlab/bootstrap.log`.
Automatic VM startup after a host reboot is enabled only after bootstrap succeeds.
First boot/bootstrap can take up to 40 minutes. Login can be available before
first-boot ConfigDB initialization finishes, so bootstrap waits up to five minutes
for the expected HwSKU and all 32 port definitions before changing configuration.
A different nonempty HwSKU is rejected with its actual value; missing/partial data
is retried and logged. The reload command also rejects an OS that is still
starting or a SwSS service that has not been active for over two minutes. These
two specific pre-reload responses are retried every five seconds for up to five
minutes, preserving SONiC's readiness checks. Other reload errors fail immediately
with command output in the guest log and a bounded error summary on the host.
See the upstream [202605 reload checks](https://github.com/sonic-net/sonic-utilities/blob/202605/config/main.py).
Close other `qm terminal` and GUI console sessions while
the installer owns the serial socket. A failed bootstrap retains the VM for
inspection and reports failure, rather than automatically deleting/retrying it.

The console shows six installation stages. Download status updates every five
seconds with received/total MiB, percentage, average transfer speed, elapsed time
and ETA when the server supplies a size. Unknown totals (including gzip output)
show processed MiB and speed without a percentage. A stalled read still produces
status and reports how long no new chunk has arrived. Disk import and serial boot
show an elapsed-time heartbeat; this indicates the installer is waiting, not
proof that the underlying task is making progress. Serial messages identify
login, script transfer and configuration/SSH checks without printing credentials.
Already running installers keep their original code/output; these changes apply
to the next run. Do not interrupt a working install solely to change its display.

Image downloads retry transport failures and transient HTTP errors up to five
attempts, with delays of 5, 10, 20 and 30 seconds. Partial data is resumed only
with a strong ETag and a validated HTTP range response for the same object. If
the server ignores ranges or supplies no strong ETag, the transfer restarts
instead of appending. Azure artifact URLs are resolved again on each attempt.
Permanent HTTP errors such as 403/404 and invalid resume responses stop the
download. Failed attempts never create a switch VM; temporary download files
are removed when the image preparation exits. Retry/resume applies within one
installer run; separate runs reuse only a completed, verified cached image.

An optional `SONIC_IMAGE` environment variable accepts an existing `.img` /
`.img.gz` or HTTPS URL for the **same build**. `SONIC_IMAGE_SHA256` verifies the
input file. A successful download is cached with a SHA-256 receipt under
`/var/lib/cyberlab-switches/images`; cached corruption stops reuse. No mutable
latest-build URL is used. Provisioning still checks guest version for local files.

After installation, attach OPNsense LAN1 to `SW_LAN1_Eth0` and Kali LAN1 to
`SW_LAN1_Eth4` in Proxmox (only move the intended LAN NIC, preserve OOBM). Leave
Proxmox VLAN tags empty: these are untagged access ports. Confirm ping through
the switch and SSH from Guacamole. Test a VM reboot and host reboot before wider
rollout. Automated tests use simulated Proxmox/serial; full VM acceptance remains
necessary. The previously confirmed manual ping used VLAN 101; new installs use
VLAN 100 as requested.

`connections.json` is prepared for the generic Guacamole catalog. A fresh GUACVM
can discover an existing SONiC VM and include its SSH connection. The switch is
not yet a Big/Mini option. Adding a switch after GUACVM installation does not
rewrite that running database: use Settings for this first Single VM test.

- [Pinned successful Azure build](https://dev.azure.com/mssonic/build/_build/results?buildId=1293322)
- [Official artifact redirect implementation](https://github.com/Azure/sonic-build-web/blob/main/sonic-build/routes/api.js)

## Naming and port mapping

| Logical front-panel port | OVS cable | Proxmox NIC | Expected SONiC port |
| --- | --- | --- | --- |
| Management | `lab1_oobm` | `net0` | `eth0` |
| 1 | `SW_LAN1_Eth0` | `net1` | `Ethernet0` |
| 2 | `SW_LAN1_Eth4` | `net2` | `Ethernet4` |
| 3 | `SW_LAN1_Eth8` | `net3` | `Ethernet8` |

The Ethernet numbering follows the current Force10-S6000 profile, not consecutive
Ethernet1/Ethernet2 names. Verify ordering after boot with `ip -br link`,
`show interfaces status` and the platform port configuration. Different HwSKUs
may use different numbering. The helper does not rename SONiC interfaces.

Cable names use `Eth0`, `Eth4`, `Eth8`, etc. to match the SONiC port number.
`SW_LAN1_Ethernet0` would exceed the 15-character interface-name limit, so only
the word Ethernet is abbreviated. `SW_LAN1_Eth0` is a data cable; management is
the distinct lowercase guest interface `eth0` on `lab1_oobm`.

### Upgrade from ordinal cable names

Previous helper versions used `SW_LAN1_port1`, `SW_LAN1_port2`, etc. A dry run
detects the owned previous naming, discovers all connected VM NICs and shows
each move to `SW_LAN1_Eth0`, `SW_LAN1_Eth4`, etc. Review the VM IDs and shut down
all VMs whose NIC bridge fields change, including OPNsense/Kali endpoints.
This is a maintenance operation that temporarily interrupts their lab traffic.
Management NIC settings, data NIC order, models, MACs and SONiC VLAN settings are
preserved. Existing SONiC configuration does not need to be reapplied.

Apply the same command after shutdown, then start the affected VMs. The helper
creates the new named bridges, updates both cable ends, and removes only old
owned bridges that have no remaining VM references or live ports. Interrupted
renames are resumable. Verify GUI inventory, link state and ICMP again afterward.

Management addresses are reserved by lab convention: LAN1 `.201`, LAN2 `.202`,
LAN3 `.203` in `172.20.0.0/24`. The helper does not assign management addresses.
Switch names must be unique on the Proxmox host. Linux interface names are limited
to 15 characters, so a long lab/switch prefix is rejected. This helper supports
`net1` through `net31`, retaining `net0` for management.

## Create two empty data cables

On the Proxmox host, from the repository root:

```bash
python3 INSTALLFILES/SONIC/switch_ports.py --switch-vmid 1901 --name SW_LAN1 --ports 2
```

The default is a read-only plan. Review the cable/NIC mapping. Shut down the switch
before applying so that data NIC enumeration happens together on the next boot:

```bash
qm shutdown 1901 --timeout 60
python3 INSTALLFILES/SONIC/switch_ports.py --switch-vmid 1901 --name SW_LAN1 --ports 2 --apply
qm start 1901
```

This creates two bridges with switch-side NICs. Other VMs remain connected to
their existing bridges until an endpoint is explicitly selected. Change `--ports`
to expand the switch later, again with the switch stopped. Reducing the number
of ports is deliberately rejected for manual review.

## Connect an endpoint

For example, move lab1-KALI02's LAN1 interface (`1005:net0`) to port 2:

```bash
python3 INSTALLFILES/SONIC/switch_ports.py --ports 2 --connect 2:1005:net0
qm shutdown 1901 --timeout 60
qm shutdown 1005 --timeout 60
python3 INSTALLFILES/SONIC/switch_ports.py --ports 2 --connect 2:1005:net0 --apply
qm start 1901
qm start 1005
```

Repeat `--connect PORT:VMID:netN` for multiple endpoints. VMs whose NICs will change
must be stopped before apply. Only the selected bridge field changes on an
endpoint; its model, MAC, firewall and other NIC settings are retained. The source
must be `lab1_lan1` by default, protecting OOBM and other networks from accidental
selection. `--source-bridge` and `--management-bridge` support other labs.

The script validates that no cable would have more than two configured VM NICs.
It rejects unmanaged bridges, unexpected live OVS ports, a switch NIC already on
another bridge, locked/templates VMs and edited persistent snippets. Existing
matching switch NICs are reused without changing their MAC addresses. A selected
test endpoint loses its old LAN1 path until SONiC forwards it to an uplink.

The helper does not configure VLANs or remove the SONiC example routed interfaces
and BGP settings. Configure those before adding a production lab uplink. Do not
connect two SONiC data ports to a single shared bridge; keep one bridge per cable.

## Persistence, diagnostics and recovery

Persistent definitions are appended directly to `/etc/network/interfaces`, which
is where Proxmox discovers bridges for Node > Network and the VM bridge selector.
Proxmox preserves source directives but does not read bridge definitions from
sourced `interfaces.d` files into that GUI list. Existing unrelated interfaces,
management IPs, routes and source directives are preserved. Pending
`/etc/network/interfaces.new` changes must be resolved first.

An earlier helper version wrote `/etc/network/interfaces.d/cyberlab-SW_LAN1.cfg`.
Rerunning this version migrates that verified helper-owned snippet into the main
file, backs up both files and removes the duplicate snippet. Existing OVS objects
and matching VM NICs are reused. If no NIC changes are needed, registration can be
applied while the VMs run. Refresh the Proxmox page after applying.

New bridges are created directly with OVS and brought up; a reload of the host's
whole network configuration is unnecessary.
No host IP, physical uplink or default route is configured on the cable bridges.

Ownership is stored in `/var/lib/cyberlab-switches/SW_LAN1.json` and OVS external
IDs. Original selected VM configurations and previous helper-owned files are
backed up under `/var/lib/cyberlab-switches/backups/` before changes.

If an operation fails, the helper stops, retains the backup, and leaves selected
VMs offline. Correct the reported fault, review another dry run, and retry the
same command. Repeated application completes partial wiring without duplicating
NICs. During a name migration, the helper removes only verified old owned bridges
after all VM references and live ports have been removed. It does not restore entire
VM configuration files. For manual recovery, use the backup to restore only the
affected NIC bridge fields with `qm set`; preserve unrelated VM configuration.

Verify cables with:

```bash
ovs-vsctl list-br
ovs-vsctl list-ports SW_LAN1_Eth0
qm config 1901
pvesh get /nodes/"$(hostname -s)"/network --output-format json-pretty
```

In SONiC, check port link state and MAC learning, then run traffic between two
explicitly connected test endpoints. Reboot the host in an agreed maintenance
window to verify persistence before integrating this into ZTD.

## Upstream and licensing

SONiC is open source. `sonic-buildimage` uses Apache 2.0; a complete image includes
components with their own licenses. Preserve applicable licenses/notices when
redistributing images or modified software. The standalone cable helper performs no image download; the installer downloads
the upstream image into a local cache.

- [SONiC build-image license](https://github.com/sonic-net/sonic-buildimage/blob/master/LICENSE)
- [SONiC VS port mapping](https://github.com/sonic-net/SONiC/issues/760)
- [Proxmox network parser and sourced-file limitation](https://github.com/proxmox/pve-common/blob/master/src/PVE/Network/Interfaces.pm)

## Guacamole frontend help and future mirroring

The portal Documentation -> SONiC LAN1 page explains NIC/cable mapping, VLAN 100,
access/trunk/routed CLI, saving configuration and troubleshooting. Examples use
the 202605 community CLI; the newly automated installation still requires lab
acceptance. Mirroring remains future work; see [MIRRORING.md](MIRRORING.md).
No mirror session or capture VM is created by the installer.

## Reset the failed LAN1 Single VM test

Run on the Proxmox node that owns VM 1901, as root:

```bash
python3 INSTALLFILES/SONIC/cleanup.py          # read-only plan
python3 INSTALLFILES/SONIC/cleanup.py --apply  # delete VM 1901 and its disks/cables
```

Cleanup requires matching SW_LAN1 ownership state, the expected VM name/OOBM
connection and ordinary VM-1901-owned disks. It refuses cleanup if any other VM
(including a snapshot NIC configuration) references one of those cables, if live
foreign ports exist, if bridge ownership/network options changed, or if Proxmox
network changes are pending. It shuts the VM down gracefully and stops if that
fails. Configuration backups are written before deletion; these are not disk
backups. Only the matching cable stanzas are removed from the main interfaces
file. No whole-host network reload is performed. Management/other lab bridges,
the downloaded image cache and prior backups are retained. Cleanup can continue
after a partial failure if the VM was already deleted but ownership state remains.

Then rerun `bash install.sh` and select Single VM -> SONiC LAN1 -> lab 1. Keep
the VM GUI console closed during automated serial bootstrap; open it afterwards.


## Big network choice and fixed endpoint wiring

After choosing Big, select **Normal OVS** (current shared LAN bridges) or **SONiC**
(three switches per lab), then choose the optional VMs. The network page shows the
additional **6 vCPU, 12 GiB RAM, 48 GiB total VM disk per lab** at defaults. Switch
resource overrides and lab count are included in minimum/total estimates. Mini
keeps Normal OVS. Single VM explicitly disables inherited Big endpoint overrides.

For direct CLI deployments, set `CYBERLAB_NETWORK_MODE=sonic` and use Big. The menu
sets this automatically. Big/SONiC requires at least eight data cables per switch;
`SONIC_PORTS` may increase that to 31. Invalid settings stop before host setup.

All three full switch installs, including download/cache, VM creation and serial
bootstrap, run sequentially inside the existing **tmux worker**, with status in
`deploy.log`. Prompts and network/resource choices finish in the foreground.
Host preparation allocates the three switch IDs, writes owned cable state and
creates only the dedicated OVS cables. OPNsense remains in the foreground for its
existing console-import sequence and uses those final cables immediately, while
skipping the reserved switch IDs. The worker installs all three switches for each
lab before Guacamole and the remaining endpoints. No temporary shared-LAN bypass
is used. A switch failure stops that worker before endpoint installation.

Lab1 retains SW_LAN1/SW_LAN2/SW_LAN3 names. Other labs use L2_SW1 through L16_SW3
so cable names remain unique and below Linux's 15-character limit (including
Ethernet120). For example lab2 Kali01 uses L2_SW1_Eth4. Each lab has its own OOBM
bridge and can reuse management .201/.202/.203 inside that isolated network.

Fresh Big/SONiC deployment still rejects existing lab VMs. After deleting the VMs,
rerun the installer: retained ownership records and empty owned cables are reused,
missing cables are recreated, and older `_portN` cables are migrated to `_EthN`
names. Configuration and ownership records are backed up before changes. A retained
switch VMID must be free, and its cables must have no VM/snapshot references or
live ports. Bridges recreated by `ifreload` may have lost OVS ownership metadata;
the installer restores it only when the retained ownership record and unchanged
persistent cable definition match. Foreign bridges and edited cable definitions stop preparation before
changes. No VM is deleted automatically; this resumes cable preparation, not a
partially installed Big deployment. The original cleanup helper remains restricted
to its owned VM1901/LAN1 target. Do not use it as a whole-Big cleanup tool.

Every port assignment is a fixed slot, never computed from the index of the
selected optional VMs. Omitted options leave the slot unused. Keep the existing
LAN1/LAN2 IPs, gateways, VM NIC numbers and OOBM wiring.

| SONiC port | SW_LAN1: current LAN1 VMs | SW_LAN2: current LAN2 VMs | SW_LAN3: new network |
| --- | --- | --- | --- |
| Ethernet0 | OPNsense net0 | OPNsense net2 | OPNsense net4 (new) |
| Ethernet4 | Kali01 net0 | Wazuh net0 | Reserved |
| Ethernet8 | VulnSrv01 net0 | VulnSrv02 net0 | Reserved |
| Ethernet12 | Kali02 net0 | AppSrv01 net0 | Reserved |
| Ethernet16 | Client01 net0 | Reserved | Reserved |
| Ethernet20 | T-Pot net0 | Reserved | Reserved |
| Ethernet24 | MrNobody net0 | MrNobody net2 | Reserved |
| Ethernet28 | Reserved | Reserved | Reserved |

The cable is SW_LANn_EthX for EthernetX. Example: Kali01 net0 goes to
SW_LAN1_Eth4; Wazuh net0 goes to SW_LAN2_Eth4. The switch's own net1 maps to
Ethernet0, net2 to Ethernet4 and so on. VM NIC index does not identify a LAN number.
The obsolete second LAN1 NIC on Kali02 is removed for new installations: it has
only net0/LAN1 and net1/OOBM. Running VMs are not edited by this code change.

OPNsense retains net0/LAN1, net1/WAN, net2/LAN2, net3/OOBM and adds net4/LAN3 in
Big/SONiC. LAN3 is 192.168.3.0/24 with gateway 192.168.3.1, VLAN 300 and initially
no endpoint VMs. opt3/vtnet4 and an IPv4 allow-to-any rule match the existing lab
LAN policy; automatic outbound NAT and all-interface Unbound cover the new LAN.
No LAN3 DHCP pool is enabled. Configuration ISO is regenerated from the current
selected mode so a prior Normal/SOniC ISO is never silently reused. There are no
switch-to-switch links; OPNsense routes between the LANs.

All switch management eth0/net0 and existing VM management NICs stay on OOBM.
Guacamole retains its external NIC and OOBM, with no switch data port. Its fresh
installation manifest selects all three switch SSH profiles for Big/SONiC.
Live Big multi-lab acceptance is still required; offline tests use stubbed host
commands. Mirroring/capture remains separate future work; Ethernet28 is available to reserve
for that later, without taking a VM's established port.

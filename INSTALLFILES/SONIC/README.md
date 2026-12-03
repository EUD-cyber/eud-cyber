# SONiC virtual switch port cables

`switch_ports.py` creates one persistent Open vSwitch bridge per virtual switch
cable on a Proxmox host. Each bridge joins one SONiC data NIC to at most one
endpoint VM NIC. Traffic between cables must be forwarded by SONiC.

This is the manual lab wiring helper, not the complete SONiC installer or native
ZTP. The tested VM image reports platform `x86_64-kvm_x86_64-r0`, ASIC `vs`,
HwSKU `Force10-S6000`, build family `202605.1293322-5febf156d`. Its native ZTP
command reports unavailable. Management at `172.20.0.201/24` and SSH through
Guacamole were verified in lab 1 before this helper was introduced. Data-plane
forwarding and persistence of these new cables still require lab acceptance.

## Naming and port mapping

| Logical front-panel port | OVS cable | Proxmox NIC | Expected SONiC port |
| --- | --- | --- | --- |
| Management | `lab1_oobm` | `net0` | `eth0` |
| 1 | `SW_LAN1_port1` | `net1` | `Ethernet0` |
| 2 | `SW_LAN1_port2` | `net2` | `Ethernet4` |
| 3 | `SW_LAN1_port3` | `net3` | `Ethernet8` |

The Ethernet numbering follows the current Force10-S6000 profile, not consecutive
Ethernet1/Ethernet2 names. Verify ordering after boot with `ip -br link`,
`show interfaces status` and the platform port configuration. Different HwSKUs
may use different numbering. The helper does not rename SONiC interfaces.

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
NICs. The helper does not automatically erase bridges or restore entire VM
configuration files. For manual recovery, use the backup to restore only the
affected NIC bridge fields with `qm set`; preserve unrelated VM configuration.

Verify cables with:

```bash
ovs-vsctl list-br
ovs-vsctl list-ports SW_LAN1_port1
qm config 1901
pvesh get /nodes/"$(hostname -s)"/network --output-format json-pretty
```

In SONiC, check port link state and MAC learning, then run traffic between two
explicitly connected test endpoints. Reboot the host in an agreed maintenance
window to verify persistence before integrating this into ZTD.

## Upstream and licensing

SONiC is open source. `sonic-buildimage` uses Apache 2.0; a complete image includes
components with their own licenses. Preserve applicable licenses/notices when
redistributing images or modified software. The helper uses the existing local
image and performs no image download or redistribution.

- [SONiC build-image license](https://github.com/sonic-net/sonic-buildimage/blob/master/LICENSE)
- [SONiC VS port mapping](https://github.com/sonic-net/SONiC/issues/760)
- [Proxmox network parser and sourced-file limitation](https://github.com/proxmox/pve-common/blob/master/src/PVE/Network/Interfaces.pm)

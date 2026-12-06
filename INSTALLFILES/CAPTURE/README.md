# NET-05: capture foundation (sprint 1)

This package installs the dedicated monitor transport and an isolated browser
Wireshark on GuacVM. It does **not** choose a source port or start mirroring.
The dropdown, SSH control API and frontend controls belong to subsequent sprints.

## Installation profiles

- Big with the **SONiC network** selection prepares the extra switch NIC before
  first boot, then attaches the capture NIC and installs Wireshark on GuacVM.
- Ordinary OVS Big/Mini does not call the capture installer, add a capture NIC,
  pull a Wireshark image, install capture services or add frontend navigation.
  Old switch state cannot enable it. Mini currently has no SONiC network option.
- Single SONiC installs the reserved monitor cable/port on the primary switch.
  Creating a standalone switch does not modify existing endpoint/GuacVM NICs.
- Single VM → GuacVM immediately offers **Without Wireshark** (default) or
  **With Wireshark — requires SONiC**, before the Big/Mini and lab selections.
  The opt-in validates the ready primary switch and its owned MIRROR cable
  before asking for WAN IP/gateway/DNS or creating a VM. A deleted previous
  GuacVM can be replaced without reinstalling the switch. No option is added
  for other endpoint VMs. An existing GuacVM can also be extended explicitly
  using the commands below.
- Extra Single switches retain their existing installation behavior; this first
  capture transport serves the primary switch only.

No web frontend Packet Capture menu is added in sprint 1. After SONiC capture installation,
the standalone GUI is available at `https://GUACVM/wireshark/`, with the existing
lab convention `ubuntu` / `Password1!`. The GUI uses its own HTTP basic
authentication inside portal HTTPS; portal session integration is future work.

## Responsibilities and identities

| Component | Responsibility |
| --- | --- |
| `CAPTURE/host.py` | Proxmox ownership journal, dedicated cable, NIC mapping and fixed OpenFlow transport |
| `SONIC/guest_config.py` | Reserved Ethernet80, no VLAN/IP on it, GRO disabled on eth21 |
| `GUACVM/capture/runtime.py` | Isolated container, capture NIC placement, stable `mirror0`, restart recovery |
| `GUACVM/capture/image.json` | Official LinuxServer image pinned by registry digest and recorded release |
| `GUACVM/capture/nginx-location.conf` | Optional HTTPS/WebSocket proxy fragment, no startup dependency on Wireshark |

```text
20 normal data ports: Ethernet0,4,...76 (unchanged)
  chosen source -- software mirror inside SONiC (not started by this package)
                      |
               Ethernet80 / eth21 / net21
                      |
               SW_LAN1_MIRROR (L2_SW1_MIRROR etc. in other labs)
                      |
               GuacVM net2, identified by MAC
                      |
               Wireshark namespace: mirror0, no IP
```

Names and VMIDs come from the lab/installation journal, not fixed 1901/1001 IDs.
The Proxmox journal is `/var/lib/cyberlab-capture/labN.json`. GuacVM receives
`/etc/cyberlab-capture.json`. WAN/OOBM MACs are recorded and may never be used as
the capture MAC. Existing occupied NICs, foreign bridges or extra cable users
cause a refusal rather than being overwritten.

## Isolation and recovery

Wireshark has its own Docker network namespace. Its only physical guest NIC is
the passed-through capture NIC, renamed `mirror0`. It also has loopback and an
interface on a dedicated internal Docker network for its GUI. These GUI/local
interfaces are hidden by initial Wireshark preferences; this hiding is a UX
default, not a security boundary. GuacVM's physical WAN and OOBM interfaces are
absent from the namespace. There is no host networking, privileged container,
Docker socket or host `/proc` mount. NET_ADMIN is scoped to the container.

The internal GUI network is shared only with the portal nginx container.
Wireshark has no published host ports. The root-owned GUI password file can be
changed independently; recreate the container to apply a changed password.

The capture MAC is matched by a networkd configuration disabling DHCP, link-local
addressing and router advertisements. A recovery timer moves that NIC into the
running container, removes addresses and enables promiscuous mode. Physical
devices return to the initial namespace when a container namespace is destroyed;
the timer finds the device by MAC even if its temporary host name changes.

The Proxmox transport timer validates VM identities, NIC MACs, ownership and live
bridge members, then atomically reconciles only its own OpenFlow cookie. It uses
fixed switch-to-capture forwarding and drops the reverse direction. Both original
endpoint MACs arrive over one monitor cable, so normal MAC learning is unsuitable.
Missing peers produce a drop-only transport. Neither timer starts source mirroring.
Timer recovery is within roughly 10 seconds after the relevant VM/container is up.

## Existing lab / manual prototype

Run the host commands from `INSTALLFILES` on the node hosting both VMs, as root.
Replace the example IDs with the actual IDs. A primary switch created by the new
installer already has its owned monitor cable:

```bash
python3 CAPTURE/host.py prepare-guac --lab 1 --vmid 1001
python3 CAPTURE/host.py install-guac --lab 1
```

Adding a NIC to a running GuacVM requires working NIC hotplug, otherwise shut it
down for `prepare-guac`, then start it before `install-guac`. The guest agent must
be installed and reachable. No full-lab reinstallation is required.

For the **verified unowned manual prototype**, explicit adoption is available:

```bash
python3 CAPTURE/host.py prepare-switch --lab 1 --vmid 1901 --adopt-test-guac 1001
python3 CAPTURE/host.py install-guac --lab 1
```

Adoption requires the expected lab VM names/OOBM and exactly switch net21 and
GuacVM net2 on the expected MIRROR bridge, with no other users. Stop the old
host-network prototype first on GuacVM (`docker stop cyberlab-wireshark`). The
new container is separately named `cyberlab-capture-wireshark`; old config/data
are retained. Existing customised nginx locations are not overwritten.

On an old switch, explicitly save Ethernet80 up without a VLAN/IP and keep GRO
off on eth21 after reboot before relying on capture; adoption does not rewrite
the switch's VLAN configuration or open a serial/SSH session. Fresh switches do
this during their existing bootstrap. The source `tc` test rules should be
removed after testing. Native SPAN displaying `active` is not proof of copies:
the successful manual PoC used software mirroring plus the fixed OVS transport.

## Inspection and cleanup

Proxmox:

```bash
systemctl status cyberlab-capture-transport.timer
journalctl -u cyberlab-capture-transport.service -n 40 --no-pager
python3 CAPTURE/host.py reconcile
```

GuacVM:

```bash
systemctl status cyberlab-capture.timer
journalctl -u cyberlab-capture.service -n 40 --no-pager
docker exec cyberlab-capture-wireshark ip -br address
docker exec cyberlab-capture-wireshark dumpcap -D
```

The GUI initially offers `mirror0` as its normal capture choice. Other local/GUI
interfaces can technically be revealed, but cannot expose GuacVM's host WAN/OOBM.

After deleting both owned VMs (including snapshots), remove only the empty owned
host cable and capture record:

```bash
python3 CAPTURE/host.py remove --lab 1
```

This command never deletes VMs/disks and refuses a bridge still used by a VM,
snapshot or other interface. Backups and image caches are retained.

## Validation and release boundary

Offline tests cover ownership checks, changed NIC MACs, profile gating, fail-closed
transport, no accidental VLAN membership and pinned/isolated container settings.
The Linux CI integration test moves a real disposable veth by MAC into a separate
network namespace, verifies no IP, checks the protected host NIC is unchanged and
repeats after simulated namespace recreation. Full Docker/Proxmox first install,
browser GUI, physical NIC return, reboot, multi-lab and throughput acceptance
remain real-lab checks; mocked commands are not evidence of those passing.

Primary references: [LinuxServer Wireshark](https://docs.linuxserver.io/images/docker-wireshark/),
[Selkies configuration](https://docs.linuxserver.io/selkies/user-guide/configuration/),
[OVS bundles](https://www.openvswitch.org/support/dist-docs/ovs-ofctl.8.txt).

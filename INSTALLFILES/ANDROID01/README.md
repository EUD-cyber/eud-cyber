# Android01 / LAN4 — mobile sprint 1

Sprint 1 provides **Single VM → Android01**, an Android evaluation VM on LAN4.
It creates and starts a VM with a verified installation ISO and a blank disk.
Complete Android setup in **Proxmox Console (noVNC)**. VM creation is not proof
that the Android desktop, persistent installation or DHCP works on your host.
Those are the live acceptance checks below.

**Next sprint:** after Single VM passes live acceptance, add Android01 as a
selectable component in **both Big and Mini**. It is deliberately absent from
their component menus now. Existing labs/firewalls/switches are not upgraded.
This sprint adds no student exercises or Notion pages.

## Lab requirements

- A fresh, isolated CyberLab on the local Proxmox node, with OPNsense running.
- Normal OVS, or a newly provisioned 20-port SONiC primary switch with VLAN400.
- `LOCAL` must support ISO storage, `LVM` must support VM disks; allow about
  2 GiB for the ISO plus the selected VM disk.
- Default Android resources: **2 vCPU, 4096 MiB RAM, 32 GiB disk**, in both Single
  resource profiles. The disk is its total blank size, not an image extension.
- Internet access from the Proxmox host to download the ISO.

The guest is **Bliss OS 16.9.7 FOSS x86_64**, an Android distribution for PCs.
This pinned compatibility image is for isolated evaluation, with no Google
account requirement. It does not reproduce physical phone radios, sensors,
Play Integrity or ARM-only apps. Desktop graphics/input compatibility still
needs testing on the target Proxmox hardware.

## 1. Prepare a new test lab

Use the ordinary repository installation procedure, with this flag set **before
starting the root installer**:

```bash
export CYBERLAB_MOBILE_ENABLED=1
bash install.sh
```

Choose Big or Mini and create a **new** lab. The flag prepares the mobile
network only; it does not install Android. Big can use OVS or SONiC; Mini uses
OVS. Finish the normal OPNsense console import and base deployment first.

Alternatively, on prepared empty lab infrastructure with LAN1/LAN2/OOBM bridges
and no existing firewall, **Single VM → OPNsense** creates the LAN3 and LAN4
gateway too. With SONiC, install a fresh primary Single switch first. Single
installs do not replace an existing OPNsense or rewrite an older switch plan.

Check OPNsense before adding Android:

| Setting | Expected value |
|---|---|
| LAN4 interface | `opt4`, `vtnet5`, `192.168.4.1/24` |
| Previous interfaces | LAN1 net0, WAN net1, LAN2 net2, OOBM net3, LAN3 net4 |
| DHCP service | Dnsmasq enabled on LAN4 only; DNS port 0 |
| DHCP pool | `192.168.4.40`–`192.168.4.199` |
| Android reservation | `192.168.4.40`, MAC `02:cb:04:00:00:<lab in hex>` |
| DHCP router / DNS | `192.168.4.1` / `192.168.4.1` (Unbound) |

For example, lab1 uses `02:cb:04:00:00:01`; lab16 uses `02:cb:04:00:00:10`.
LAN4 has no IPv6 addressing, RA or IPv6 pass rules in this sprint.

## 2. Create Android01

Start the installer again. Choose **Single VM → Android01 (LAN4, sprint 1)**,
then the resource profile and the same lab number. The default resources are
identical in both profiles while this first VM is being evaluated.

The installer checks bridges, duplicates, ISO storage, the running firewall's
net5 cable and the ISO checksum before creating the VM. Cable checks cannot
confirm the configuration imported inside OPNsense; verify that separately.

The VM uses Q35, UEFI without Secure Boot keys, a VirtIO SCSI disk, standard VGA
and **one VirtIO Ethernet NIC**. It has no OOBM NIC, guest VNC/SSH service or ADB
port forwarding. Open its Proxmox Console; no Android Guacamole connection is
advertised in sprint 1.

For the first smoke test, choose a **live boot** entry in the ISO menu and
complete the on-screen Android setup. Live changes may disappear on restart.
If the desktop is black, edit the selected guest boot entry and try the
software rendering parameter `HWACCEL=0`, following the
[Bliss graphics guidance](https://blissos.github.io/Documentation/knowledgebase/graphics-explain/).
Do not change the Proxmox host's kernel parameters or add GPU passthrough for
this test. Record any graphics/input failure before continuing.

For persistence, restart into the ISO's installer and select **only this VM's
new virtual disk**. Use its UEFI installation flow (EFI system partition plus
an ext4 Android partition), then install the bootloader. Follow the
[upstream VM installation instructions](https://docs.blissos.org/installation/install-in-a-virtual-machine/).
After installation, shut down the guest, set **scsi0 first** in Proxmox Boot
Order and detach the ISO. Confirm a second boot from disk. UEFI bootloader and
graphics problems are acceptance failures to resolve before the next sprint.
No unattended OS-installation or clean baseline snapshot is claimed here.

## 3. Live acceptance checklist

Record the lab number, OVS/SONiC mode, Proxmox version, CPU model and VMID.

1. Confirm the Android desktop loads and keyboard/mouse work in noVNC.
2. Confirm wired Ethernet receives `192.168.4.40/24`, gateway and DNS `.4.1`.
   Inspect the lease in OPNsense Dnsmasq; Android uses Ethernet, not virtual Wi-Fi.
3. Open an HTTP and an HTTPS website in Android. Confirm DNS resolution works.
4. Confirm gateway ping works if the guest provides a terminal/ping tool.
5. Confirm new connections from LAN4 to LAN1/LAN2/LAN3/OOBM are blocked,
   including the firewall GUI/SSH. Inspect OPNsense live firewall logs.
6. Confirm a LAN1 client cannot initiate a connection to LAN4. The generated
   rules precede the older data-zone allow-any rules. Stateful replies remain
   allowed for explicitly permitted flows.
7. Leave Android USB/wireless debugging disabled; the installer does not enable
   or forward ADB. Restart Android and check DHCP again. If installed on disk, detach the ISO
   and confirm the desktop and settings survive another reboot.
8. For SONiC, confirm VLAN400 has Ethernet52 and Ethernet56 as untagged members,
   and the VM's Proxmox VLAN Tag field is empty. Existing VLAN100/200/300 traffic
   and the separate OOBM interface must still work.

LAN4 permits DHCP, DNS and ICMP to its gateway, plus Internet TCP80/TCP443 and
UDP123. Private/upstream management destinations and the firewall itself are
blocked before the Internet rules. Other new connections are denied. Open
specific inter-zone rules later when a particular exercise requires them.

## 4. Observe packets

**OVS:** on the Proxmox node, capture the Android VM's net0 TAP interface.
Replace `1001` with the Android VMID printed by the installer:

```bash
# Install tcpdump first if it is unavailable on the host.
ANDROID_VMID=1001
ip link show "tap${ANDROID_VMID}i0"
tcpdump -ni "tap${ANDROID_VMID}i0" -s 0 -w /tmp/lab1-android01.pcap
```

Stop with Ctrl+C after renewing Ethernet or opening a website. Download that
file through your usual administration connection and open it in Wireshark.
Replace the output filename's lab number when testing another lab. Capture on
the TAP sees traffic entering/leaving this VM. The OVS bridge's own internal
interface does not reliably expose switched unicast traffic, so capturing only
`lab1_lan4` is insufficient. Capture files are local evidence; they are not
committed automatically.

**SONiC:** use the existing Guacamole **Packet Capture** feature to mirror the
Android cable `Ethernet56`, or the firewall LAN4 cable `Ethernet52`. Android
and OPNsense are on separate host cables; capturing the old `lab1_lan1` bridge
will not capture their VLAN400 conversation. Capture setup and Wireshark must
already be installed for this frontend feature.

Useful Wireshark display filter:

```text
udp.port == 67 || udp.port == 68 || arp || dns || icmp || tcp.port == 443
```

Look for DHCP Discover/Offer/Request/ACK, gateway ARP, DNS queries/responses and
TLS handshakes. HTTPS content stays encrypted without session keys; a server
private key alone does not decrypt modern TLS sessions.

## Image integrity and troubleshooting

The ISO is downloaded from the
[official Bliss SourceForge file page](https://sourceforge.net/projects/blissos-x86/files/Official/BlissOS16/FOSS/Generic/Bliss-v16.9.7-x86_64-OFFICIAL-foss-20241011.iso/download).
Pinned SHA256:

```text
735cb962ec6bd92b62eb82a812831a38d79a0dfdf12b7973d2d0f7ab001ba68e
```

The cache lives in the selected ISO storage and is checked on reuse. During a
download, the installer prints progress approximately every five seconds:
downloaded MiB, total size/percentage when supplied by the server, average
speed, elapsed time and estimated remaining time. It then displays a separate
SHA256 verification stage. Cached ISOs show checksum progress without being
downloaded again. Servers without Content-Length show bytes/speed rather than
an invented percentage or ETA. A blocked network read may take up to 60 seconds
to time out.

For a local CyberRepo mirror, export **both** `ANDROID01_ISO_URL` and
`ANDROID01_ISO_SHA256` before starting the installer. Preserve upstream license
and source obligations when redistributing images; this repository contains
the integration code, not the OS image.

- **Missing LAN4 / old switch plan:** use a fresh test lab as above. Re-running
  Single will not upgrade an existing firewall or repurpose occupied ports.
- **No DHCP:** inspect the imported opt4/Dnsmasq settings and net5 cable; do not
  confuse a running VM with a configured guest network.
- **Checksum failure:** inspect the named cached file/mirror before retrying.
  A failed or partial download cannot create a VM.
- **VM creation/start failure:** any partially created VM is retained for
  inspection. No automatic VM deletion or duplicate retry is performed.

Automated tests cover menu scope, hardware, DHCP XML, policy ordering, safe OVS
bridge preparation, fixed VLAN400 wiring, legacy-switch rejection, checksum
failure and mocked VM creation. Linux CI also runs the actual firewall config
generator. They do **not** substitute for the live Android/OPNsense checklist.

The DHCP XML targets the [OPNsense 25.7 Dnsmasq model](https://github.com/opnsense/core/blob/stable/25.7/src/opnsense/mvc/app/models/OPNsense/Dnsmasq/Dnsmasq.xml).

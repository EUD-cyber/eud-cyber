# Android01 — automatic disk installation and Guacamole access

**Single VM → Android01 (LAN4 + OOBM, ZTD)** installs Android on its own disk,
configures both NICs and registers a VNC connection in the lab frontend.
Students open **Android01 GUI** in Connections; they need no Proxmox account.

The guest is pinned **Bliss OS 16.9.7 FOSS / Android 13 x86_64**. It runs directly
as a Proxmox VM, with software graphics (`HWACCEL=0`) persisted in the bootloader.
No nested Android emulator or Android VNC app is required. This is a training
image, not a physical phone: radios, Play Integrity and ARM-only apps differ.

Android remains Single-only while the new ZTD workflow is tested in the target
lab. After that acceptance, add it as a selectable component to both Big and
Mini. Existing Live ISO VMs and existing firewall/switch configurations are not
silently replaced. No Notion pages or student exercises are created here.

## Requirements and installation

- Fresh CyberLab networking with OPNsense LAN4 running: `192.168.4.1/24`, DHCP
  reservation for Android and the existing mobile isolation rules.
- Normal OVS (`labN_lan4`), or a ready primary SONiC switch with VLAN400 and the
  reserved Android cable Ethernet56. OPNsense uses Ethernet52/net5 for LAN4.
- An existing `labN_oobm` OVS bridge. Keep WAN/LAN1/LAN2/LAN3 unchanged.
- Default VM resources: **2 vCPU, 4096 MiB RAM, 32 GiB total disk**. The disk size
  is its total capacity. Allocate VM disk storage plus roughly 5 GiB for the ISO
  and reusable image cache, and at least 8 GiB additional temporary build space.
- `LOCAL` supports ISO content; `LVM` supports VM disks and baseline snapshots.
  The node downloads the ISO and installs missing disk builder packages with
  `apt-get --no-install-recommends`. No host bootloader is installed.
- GuacVM in the same lab/node needs its working QEMU guest-agent and the current
  installation-manifest/reconciler. If GuacVM is installed later, its fresh
  installation discovers the ready Android console automatically.

Update the complete checkout, then start the normal installer as root:

```bash
git pull --ff-only
bash install.sh
```

Choose **Single VM → Android01 → resource profile → lab number**. Lab numbers
are **1–16**; a value such as `1012` is a VMID, not a lab number.
The installer refuses duplicate Android VMs or conflicting ownership state.
Use a fresh test lab when an earlier Live ISO Android VM already occupies the
role. Do not delete a working VM merely to obtain the new progress display.

To prepare mobile networking in a fresh full Big/Mini lab before adding Android:

```bash
export CYBERLAB_MOBILE_ENABLED=1
bash install.sh
```

This prepares LAN4 only. Android is subsequently installed through Single VM.
New Single OPNsense already includes LAN3/net4 and LAN4/net5; for SONiC, create
its fresh primary switch first. Complete the firewall configuration import.

## What ZTD does

1. Checks lab bridges, firewall cabling, storage, VM names, MACs and ownership.
2. Downloads or rechecks the pinned ISO. Progress reports size, percentage when
   known, average speed, elapsed time and ETA; checksum checking is a separate
   stage. Slow reads can take up to 60 seconds to time out.
3. Builds a new GPT disk image with an EFI system partition and an ext4 Android
   partition, using only newly created regular image files and owned loop
   devices. The vendor system image is preserved. The image is cached by the
   ISO checksum, disk size and integration recipe hashes.
4. Creates the VM, imports that prepared disk, attaches LAN4 and OOBM, and boots
   from disk with no ISO attached. The UEFI fallback loader includes `HWACCEL=0`.
5. Completes initial setup, chooses Launcher3, disables the empty default lock
   screen, configures OOBM and stops network ADB. Later boots preserve student
   settings instead of reapplying the initial launcher/device preferences.
6. Waits for real guest readiness through the local serial socket, installs the
   isolated OOBM VNC relay, shuts Android down cleanly, creates `First_snapshot`,
   restarts and checks readiness again.
7. Updates the same-lab GuacVM manifest through its guest-agent. Connections
   reconciles the Android01 VNC entry automatically. Existing nonempty custom
   Android profiles and manual connection ownership are protected.

## Two NICs and console endpoint

| Purpose | Interface / address | Gateway |
|---|---|---|
| Android exercise traffic | net0 / eth0, `192.168.4.40/24` | `192.168.4.1` |
| Android management NIC | net1 / eth1, `172.20.0.40/24` | None |
| Managed VNC relay | `172.20.0.240:5900` on this lab's OOBM | None |
| GuacVM allowed source | `172.20.0.1` | Existing configuration |

The **VNC endpoint is the relay at .240**, not an Android app on .40. It carries
Proxmox's VM console through `qm vncproxy`, so display/input works independently
of Android screen-capture APIs. The relay verifies the VMID, name, SMBIOS UUID
and OOBM attachment before each connection. Students receive no Proxmox login
or API credentials. Each lab gets its own generated VNC password.

Each relay has a separate Linux network namespace and its own OOBM veth cable.
Repeated 172.20.0.x addresses in labs 1–16 are never added to the host's shared
routing namespace. The namespace has no default route and forwarding is off.
Only the same-lab GuacVM source and a local namespace health probe are accepted.
The private VNC transport stays on OOBM; no public VNC/NAT port is created.

The managed service is `cyberlab-android-console-N.service`; ownership and its
private credential are in `/var/lib/cyberlab-android/labN.json` (root-only).
Do not publish that file or the generated GuacVM manifest.

## Live acceptance in the actual lab

Confirm the installer finishes with **Android ZTD complete** and then:

1. Open **Connections → Android01 GUI** and check display, mouse and keyboard.
2. Verify LAN4 `.4.40`, OOBM `.0.40` and default gateway only through LAN4.
3. Open an HTTP/HTTPS website and confirm LAN4 DHCP/DNS and firewall logs.
4. Confirm the configured LAN4 restrictions to other data zones remain intact.
5. Save a harmless file or setting, restart Android, and confirm it persists.
6. Confirm the frontend reconnects after restart without Proxmox login.
7. For SONiC, verify VLAN400 members Ethernet52/Ethernet56 are untagged and the
   Proxmox VLAN Tag fields are empty. Verify the existing lab networks still work.

Automated Linux tests cover the installation plan, disk/ownership guards,
registration, and real OVS namespace isolation with duplicate lab IPs. The
opt-in KVM acceptance runner builds and boots the real pinned OS, exercises VNC
password authentication and input, makes an offline baseline snapshot, reboots,
and checks persistent data and both interfaces. It deliberately refuses to run
on a Proxmox host; use disposable Linux for that developer test:

```bash
sudo python3 INSTALLFILES/tests/installer/android_ztd_live.py \
  --iso /path/to/Bliss-v16.9.7-x86_64-OFFICIAL-foss-20241011.iso \
  --image /var/tmp/android-ztd-validation.qcow2 \
  --artifacts /var/tmp/android-ztd-evidence
```

That test needs QEMU/KVM, OVMF, disk builder tools, Pillow and cryptography.
The actual node's `qm`, storage, systemd and guest-agent integration still need
live acceptance on the target Proxmox environment. Tests do not claim that
pve01 or an existing student's VM has been modified.

## Observe packets

For OVS, capture the Android net0 TAP interface on Proxmox, replacing the VMID:

```bash
ANDROID_VMID=1012
ip link show "tap${ANDROID_VMID}i0"
tcpdump -ni "tap${ANDROID_VMID}i0" -s 0 -w /tmp/android-lan4.pcap
```

Stop with Ctrl+C and download the capture using your administration connection.
An OVS bridge's own internal interface does not reliably show switched unicast
traffic. For SONiC, use the existing Packet Capture feature on Ethernet56 or
Ethernet52. A Wireshark display filter for the first checks is:

```text
udp.port == 67 || udp.port == 68 || arp || dns || icmp || tcp.port == 443
```

HTTPS content requires authorized session keys to decrypt; the server's private
key alone does not decrypt modern TLS sessions. Console VNC traffic is on OOBM,
separate from the exercise capture on LAN4.

## Recovery and image integrity

- Failed VM creation, boot, shutdown or registration retains the VM for inspection.
  No existing VM is destroyed or formatted automatically.
- Guest bootstrap log: `/data/local/cyberlab/bootstrap.log`. An administrator
  can inspect the serial console with `qm terminal VMID`.
- Console service: `journalctl -u cyberlab-android-console-N.service`.
- To retry registration after fixing GuacVM guest-agent/manifest availability:
  `python3 INSTALLFILES/ANDROID01/register_connection.py N`.
- Do not remove ownership state while its VM or relay is still in use. A changed
  SMBIOS UUID or a replacement VM is rejected instead of receiving console access.
- `ANDROID01_BOOT_TIMEOUT` is 600 seconds by default (allowed 60–3600).
- Advanced diagnostic mode: `ANDROID01_MODE=live` retains the earlier Live ISO
  workflow. It does not install Android on disk or create managed console access.
- A CyberRepo mirror may override `ANDROID01_ISO_URL` together with
  `ANDROID01_ISO_SHA256`; ZTD requires the exact pinned ISO checksum below.

Official image: [Bliss SourceForge file page](https://sourceforge.net/projects/blissos-x86/files/Official/BlissOS16/FOSS/Generic/Bliss-v16.9.7-x86_64-OFFICIAL-foss-20241011.iso/download).

```text
735cb962ec6bd92b62eb82a812831a38d79a0dfdf12b7973d2d0f7ab001ba68e
```

The ISO, generated OS disks, passwords and node state are not shipped in Git.
The integration generates a modified plaintext init inside the disk's initrd;
its vendor notices remain intact. See [third-party notices](../../THIRD-PARTY-NOTICES.md)
for source/license obligations when redistributing a prepared image.

# OT-SRV01 — LAN3/OT container host

Optional Ubuntu Server VM using the same Ubuntu 24.04 image selection as the
other general lab servers. Choose **OT-SRV01 (LAN3/OT)** in Big/Mini optional
components or **Single VM**. Both use `ot-srv01_install.sh`, the local
`OT-SRV01_userdata.yaml` and this folder's `connections.json`.

| Setting | Default |
| --- | --- |
| Proxmox name / guest hostname | `labN-OT-SRV01` / `ot-srv01` |
| Big | 2 vCPU, 4 GiB RAM, +32 GiB disk expansion |
| Mini | 2 vCPU, 2 GiB RAM, +32 GiB disk expansion |
| net0 — LAN3/OT | `192.168.3.20/24`, gateway/DNS `192.168.3.1` |
| net1 — OOBM | `172.20.0.30/24`, no gateway |
| SSH | `ubuntu` / `Password1!`, port 22 |
| Exercise workspace | `/opt/ot-lab/` |

`OTSRV01_CPU`, `OTSRV01_MEM` (MiB) and `OTSRV01_HDD` override hardware.
The requested disk is added to the cloud image's existing size, like other
general server installers. The VMID is allocated from the selected lab's free
endpoint range; the switch ID range x901–x999 is excluded. Duplicate VM names
are rejected, never suffixed with a conflicting static IP.

## What is installed

Docker Engine, Docker Compose v2, SSH and QEMU Guest Agent. The user `ubuntu`
belongs to the Docker group. A fresh local userdata snippet is generated for
each attempt, rather than reusing an old file. The installer checks cloud-init
completion and service health before shutdown, `First_snapshot` and restart.
Failed attempts retain the VM/logs and do not create a success snapshot.

The guest downloads the tank, cooling and separate OpenPLC runtime Compose
folders from the installer's Git commit, checking each file against a SHA256
catalog. Every function has an English README. Files live under `/opt/ot-lab/`;
its `EXERCISES.md` is the operations index. AppSrv01 prepares a ready-made OT-HMI
visual demo plus FUXA, MQTT and
Node-RED files for traffic across LAN2/LAN3. No OT images are pulled/built and no
exercise containers start automatically. Explicit Compose start is required;
all stacks use `restart: "no"`. Docker and SSH themselves run normally.
See [Compose setup and existing-VM download instructions](../DOCKERFILES/OT-LAB/README.md)
and the [student exercises](../../EXERCISES/README.md). Local/published assets
must match; deploy from a clean, pushed checkout. Edited downloaded files are
preserved rather than silently overwritten during updates.

## Network modes

- **Big + SONiC:** net0 → `SW_LAN1_Eth72` → Ethernet72, untagged VLAN 300.
  Other labs use their existing shortened cable prefix. Full installation sets
  the initial description `OTSRV01 / net0` when selected. Ethernet76 is reserved
  for MrNobody's LAN3 interface. OOBM remains on `labN_oobm`.
- **Normal OVS Big/Mini with OT selected:** the host creates `labN_lan3` and the
  new OPNsense receives net4/vtnet4, interface **LAN3/OT**, `192.168.3.1/24`.
  The existing LAN1/LAN2/OOBM and WAN assignments stay in place. The generated
  lab firewall policy permits LAN3 outbound traffic; review lab rules for any
  segmentation exercise. No DHCP service for LAN3 is added; this VM uses static IP.
- **Single with an existing primary SONiC:** detects the ready saved port plan
  and uses Ethernet72/VLAN300. The immediately previous plan, in which Ethernet72
  was an unused VLAN300 access port, is accepted without changing the switch.
  A VM/snapshot already using that cable stops installation. This does not
  validate or overwrite manual switch VLAN changes; restore VLAN300 if changed.
- **Single with Normal OVS:** creates only the isolated `labN_lan3` bridge when
  missing. It does not hot-add NICs or change the configuration of an existing
  firewall. The existing lab must already have working LAN3 gateway/DNS access
  before guest package installation can complete.

**Single VM → OPNsense (Big or Mini)** now always prepares LAN3/OT for a new
firewall, so it can be installed before Single OT-SRV01. Normal OVS creates/reuses
`labN_lan3`; an existing ready SONiC lab uses Ethernet48/VLAN300 instead. Both
create OPNsense net4/vtnet4 with `192.168.3.1/24`, DNS listening on all interfaces,
automatic outbound NAT and the lab allow rules for LAN1/LAN2/LAN3 in both routed
directions. WAN address selection remains interactive. Existing firewall VMs
are still rejected rather than overwritten; this creates a replacement only
after the previous VM has been removed by the operator.

For an older OVS firewall you want to keep, shut down OPNsense, add a VirtIO NIC as **net4** on
`labN_lan3`, start it, then assign **vtnet4** in OPNsense as LAN3/OT with static
`192.168.3.1/24`. Configure DNS access, outbound NAT and exercise firewall rules
as needed. Verify connectivity before installing the OT guest. The selected
Single installer will create the bridge, or prepare it first from Proxmox:

```bash
cd /root/eud-cyber/INSTALLFILES
python3 OT-SRV01/lan3.py --lab 1            # inspect without changes
python3 OT-SRV01/lan3.py --lab 1 --apply    # persistent isolated bridge only
```

No global `ifreload` is needed for this isolated bridge. Pending host-network
changes, conflicting definitions and an unowned runtime bridge cause a stop.
The existing host configuration is backed up before adding a stanza.

## Guacamole

Fresh GuacVM manifests include the SSH profile only when OT-SRV01 is selected or
discovered in that lab. After Single installation, the installer also appends
the profile to an existing same-lab GuacVM manifest through QEMU Guest Agent.
The existing portal worker creates it while preserving manual edits/removals.
No new web service connection is created for applications that are not running.

If GuacVM was stopped/unreachable or lacks the current manifest mechanism, retry
on Proxmox after it is ready:

```bash
cd /root/eud-cyber/INSTALLFILES
python3 OT-SRV01/register_connection.py 1
```

Alternatively add SSH to `172.20.0.30:22` in Settings → VM Connections. Registration
failure does not remove a healthy OT VM. The guest agent must be reachable on
the local Proxmox node; no network SSH credentials are used by registration.

## Acceptance after installation

1. Cloud-init reports done; Docker, SSH and QEMU Guest Agent are active.
2. `docker compose version` works; `docker ps -a` shows no exercise containers.
3. SSH works through Guacamole on OOBM, and the data gateway is reachable.
4. On SONiC verify Ethernet72 is VLAN300 and the VM is on its dedicated cable.
5. Reboot and confirm configuration and the empty exercise workspace persist.

Host logs: `INSTALLFILES/LOGS/OT-SRV01_labN_*.log`. Guest failure marker:
`/var/lib/cyberlab-ot/bootstrap.failed`; inspect `/var/log/cloud-init-output.log`.
These are real-lab acceptance steps, not claims established by mocked host tests.

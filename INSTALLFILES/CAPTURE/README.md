# NET-05: Packet Capture and isolated Wireshark

This package installs the dedicated monitor transport, isolated browser Wireshark
and a Packet Capture tab on GuacVM. Installation does not start source mirroring.
The tab selects one of the primary SONiC switch's 20 data ports and starts or
stops owned Linux `tc` software mirror rules through a restricted SSH endpoint.

## Installation profiles

- Big with the **SONiC network** selection prepares the extra switch NIC before
  first boot, then attaches the capture NIC and installs Wireshark on GuacVM.
- Ordinary OVS Big/Mini does not call the capture installer, add a capture NIC,
  pull a Wireshark image, install capture services or add frontend navigation.
  Old switch state cannot enable it. Mini currently has no SONiC network option.
- Single SONiC installs the reserved monitor cable/port on the primary switch.
  Its serial bootstrap also installs the restricted capture helper and SSH key,
  and pins the switch host key, before marking the switch ready. No GuacVM is
  needed for this step, and no source mirror is started.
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

The Packet Capture tab appears only when capture installation is enabled. It
offers all 20 ports, including empty ports, RX/TX/both, start, stop and refresh.
Description and VLAN membership come from live SONiC ConfigDB. Attached VM names
come separately from a Proxmox snapshot refreshed by the host timer; stale
snapshots are identified. Renaming a VM or port description does not rename cables.

Wireshark can be embedded or opened at `https://GUACVM/wireshark/`. There is no
separate Wireshark password, matching this trusted lab portal's existing access
model. It has no published Docker ports; access goes through portal HTTPS.

If the Wireshark window is closed inside the desktop, use **Genstart Wireshark**
on the Packet Capture page. After confirmation it restarts only the owned
Wireshark container, restores `mirror0`, waits for the GUI endpoint and reloads
the embedded view. This affects the shared lab desktop: unsaved recordings are
lost, while saved/uploaded files and the switch's source-mirroring rules remain.
Start a new recording explicitly after restart. A browser refresh or opening a
new tab alone does not relaunch a closed application. The API has no Docker
socket or arbitrary container/command parameter; the fixed root helper performs
this optional capture-only operation. A missing/unowned container is refused.

The root broker requests the fixed on-demand systemd unit
`cyberlab-capture-viewer-restart.service`. It cannot directly run the runtime
inside `guac-nat-api`'s `ProtectSystem=strict` sandbox: that inherited read-only
namespace prevents creating the capture lock. The NAT sandbox stays unchanged;
the separate service performs the same ownership checks and uses the existing
capture lock. Detailed restart errors are available on GuacVM with
`journalctl -u cyberlab-capture-viewer-restart.service -n 40 --no-pager`.
Installation happens during GuacVM cloud-init, before its first poweroff and
snapshot. A readiness marker gates that poweroff; capture failure leaves the VM
available for inspection. There is no second image-install boot stage.

GuacVM preparation pins frontend/API/capture files from the local checkout by
Git commit and SHA256. A small cloud-init downloader fetches and verifies all
files before application startup; source bodies are not duplicated in userdata.
Capture uses the same verified local files, with private per-lab state in a small
root-only loader. Missing local files stop preparation; download/checksum errors
stop guest installation without a success marker. See [asset delivery and
pre-boot size recovery](../GUACVM/ASSET-DELIVERY.md). Docker images and distribution
packages still use their normal download paths.

## Responsibilities and identities

| Component | Responsibility |
| --- | --- |
| `CAPTURE/host.py` | Proxmox ownership journal, dedicated cable, NIC mapping and fixed OpenFlow transport |
| `SONIC/guest_config.py` | Reserved Ethernet80, no VLAN/IP on it, GRO disabled on eth21 |
| `SONIC/capture_control.py` | Forced-command JSON endpoint, live ports, owned tc start/stop and counters |
| `SONIC/capture_provision.py` | Switch installer provisions restricted SSH key and pins host key over trusted serial |
| `GUACVM/capture/control.py` | Root broker via existing local NAT Unix helper; fixed target and allowlisted actions |
| `GUACVM/topology-api/capture_api.py` | Feature-gated portal API, no SSH key or Docker socket in API container |
| `GUACVM/capture/runtime.py` | Isolated container, capture NIC placement, stable `mirror0`, restart recovery |
| `GUACVM/capture/image.json` | Official LinuxServer image pinned by registry digest and recorded release |
| `GUACVM/capture/nginx-location.conf` | Optional HTTPS/WebSocket proxy fragment, no startup dependency on Wireshark |

```text
20 normal data ports: Ethernet0,4,...76 (unchanged)
  chosen source -- software mirror inside SONiC (started explicitly from the tab)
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
Wireshark has no published host ports and no separate basic-auth prompt.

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

### First boot stopped by a registry rate limit

The pinned Wireshark image pull retries temporary registry/rate-limit and network
errors up to five times, with 5/10/20/40-second delays and one shared 30-minute
download budget. Authentication errors and missing image manifests fail directly;
the installer never substitutes an unpinned tag. Docker output is printed after
each attempt. A failed pull keeps the VM available for inspection and does not
mark capture installation ready.

If an older installer stopped with `retry-after` or `toomanyrequests` in
`/var/log/cloud-init-output.log`, keep the VM. After the fix is merged, update
only the capture runtime inside GuacVM and rerun its existing bootstrap:

```bash
curl -fL --retry 5 -o /tmp/cyberlab-capture-runtime.py \
  https://raw.githubusercontent.com/EUD-cyber/eud-cyber/main/INSTALLFILES/GUACVM/capture/runtime.py
python3 -m py_compile /tmp/cyberlab-capture-runtime.py
sudo install -m 0644 /tmp/cyberlab-capture-runtime.py /opt/guacamole/capture/runtime.py
sudo python3 /opt/cyberlab-capture/bootstrap.py
```

Stop if any command fails. The bootstrap checks the capture API and Wireshark
GUI before returning successfully. Once it succeeds, verify the portal, then:

```bash
sudo touch /var/lib/cyberlab-guac-ready
sudo poweroff
```

If the host installer has already timed out, finish the snapshot/start steps
on Proxmox after `qm status 1001` reports `stopped` (use the actual GuacVM ID):

```bash
qm snapshot 1001 First_snapshot --description "Clean baseline after capture recovery"
qm start 1001
```

The original cloud-init error remains in its historical status/log. Do not run
`cloud-init clean` or repeat the entire first-boot script: that would rerun unrelated
provisioning. Recovery reuses the existing database, capture identity and files.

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
be installed and reachable. Close other switch serial consoles while provisioning
the switch's restricted control key. GuacVM installation only reads the existing
host-side credentials; it never opens serial or configures the switch. No full-lab
reinstallation is required. To upgrade an already registered GuacVM, update the
repository and repeat `install-guac`.

For a primary switch installed before control provisioning was moved into the
SONiC installer, run this **switch-only** upgrade once before installing GuacVM:

```bash
python3 CAPTURE/host.py install-control --lab 1
```

Close switch serial consoles first. This provisions only the switch helper/key
and host-side credentials; it does not install GuacVM or start mirroring.

The host pins existing public host keys from the switch's effective `sshd -T`
configuration through its local serial console, never unauthenticated `ssh-keyscan`.
RSA-only SONiC images are supported. Public keys are derived using `ssh-keygen -y`
when `.pub` files are absent; host private keys stay on the switch. No host keys
are generated or replaced, and strict host-key verification remains enabled.
The root-owned GuacVM client key remains Ed25519 and can invoke only
the installed JSON helper through a forced command, with forwarding/PTY disabled.
It is not a Wireshark login and is not exposed to the browser or API container.

For the **verified unowned manual prototype**, explicit adoption is available:

```bash
python3 CAPTURE/host.py prepare-switch --lab 1 --vmid 1901 --adopt-test-guac 1001
python3 CAPTURE/host.py install-control --lab 1
python3 CAPTURE/host.py install-guac --lab 1
```

Adoption requires the expected lab VM names/OOBM and exactly switch net21 and
GuacVM net2 on the expected MIRROR bridge, with no other users. Stop the old
host-network prototype first on GuacVM (`docker stop cyberlab-wireshark`). The
new container is separately named `cyberlab-capture-wireshark`; old config/data
are retained. Existing customised nginx locations are not overwritten.

On an old switch, explicitly save Ethernet80 up without a VLAN/IP and keep GRO
off on eth21 after reboot before relying on capture; adoption does not rewrite
the switch's VLAN configuration. The explicit `install-control` opens serial; GuacVM does not. Fresh switches do
this during their existing bootstrap. The source `tc` test rules should be
removed after testing. Native SPAN displaying `active` is not proof of copies:
the successful manual PoC used software mirroring plus the fixed OVS transport.

## Uploaded files and saved captures

The Packet Capture page includes a shared lab file library. Upload a `.pcap` or
`.pcapng`; the API validates PCAP record framing or PCAPNG block framing and stores
it under an opaque generated filename. It does not dissect packets or run an
uploaded file as a command. The original name is retained for display/download.
Names containing paths are rejected; duplicate names get different stored IDs.

Select **Åbn i Wireshark** to reveal the exact path and show Wireshark. In Wireshark,
choose **File → Open** and paste that path. This first version provides the file
path rather than remotely launching another GUI process. Uploaded files are
read-only inside Wireshark under `/captures`.

To keep a live capture, stop recording in Wireshark, choose **File → Save As** and
save as `/captures/saved/lesson.pcapng`. Select **Opdater filer** in the portal.
Saved and uploaded files appear in the same list, with their origin, size and
timestamp. Both support download and **Slet** with confirmation. Deleting a file
does not close a Wireshark window that already has it open, stop source mirroring
or change VLAN/VM configuration. Save completed files directly in this folder,
not in subdirectories; the library ignores symlinks and unknown extensions.

Upload admission limits are 100 MiB per file, 1 GiB of files in the library and
100 files, with 256 MiB of guest free space reserved during upload. A SQLite write
transaction serializes upload/delete operations; rejected uploads remove their
partial files. These limits apply to API uploads. Wireshark writes its save
directory directly, so they are not a filesystem quota on live captures. A long
recording or direct save can exceed the library threshold; monitor guest disk
space and use Wireshark capture ring buffers when appropriate. Further uploads
are refused once the library exceeds the threshold; files are never automatically
deleted to make room.

Library data is stored on GuacVM under `/opt/guacamole/data/capture-files`.
`content` is mounted read-only into Wireshark; `saved` is a separate writable
mount owned by UID/GID 1000. The API uses the existing `/data` bind mount and gets
no Docker socket or new privilege. Both directories persist across reboot and
container recreation. Deleting/reinstalling the GuacVM disk loses its files;
download them or back up this directory while no uploads/saves are in progress.

New capture-enabled installs include the library automatically. For an existing
registered capture GuacVM, update the repository and run on Proxmox:

```bash
cd /root/eud-cyber/INSTALLFILES
python3 CAPTURE/host.py install-guac --lab 1
```

This refreshes the API, frontend, bounded upload proxy and container mounts.
Container recreation can interrupt an unsaved recording, so save captures before
upgrading. It does not reconfigure the switch. Ordinary OVS/GuacVM without
capture keeps the file panel hidden and rejects file operations.

## Inspection and cleanup

Proxmox:

```bash
systemctl status cyberlab-capture-transport.timer
journalctl -u cyberlab-capture-transport.service -n 40 --no-pager
python3 CAPTURE/host.py reconcile
```

Switch-only provisioning failures are recorded inside SONiC in
`/var/lib/cyberlab/capture-deploy.log`, separately from the VLAN bootstrap log.
The host error identifies the capture step and includes a bounded error detail.

GuacVM:

```bash
systemctl status cyberlab-capture.timer
journalctl -u cyberlab-capture.service -n 40 --no-pager
docker exec cyberlab-capture-wireshark ip -br address
docker exec cyberlab-capture-wireshark dumpcap -D
```

The GUI initially offers `mirror0` as its normal capture choice. Other local/GUI
interfaces can technically be revealed, but cannot expose GuacVM's host WAN/OOBM.

## Using Packet Capture

1. Select the data port and RX, TX or both. Empty ports are valid choices.
2. Select **Start spejling**. Starting another source replaces only this helper's
   previous filters. A modified/unowned reserved filter causes a refusal.
3. Open Wireshark, choose `mirror0` and start capture. Generate known traffic on
   the source VM, for example ping; use display filter `icmp || arp`.
4. Select **Stop spejling** to remove owned filters. Existing capture packets stay
   visible in Wireshark. VLANs, IP addresses and VM NIC attachments are unchanged.

"Regler aktive" means the expected tc filters exist, not verified packet delivery.
After a switch reboot, the journal can show "Kræver kontrol" because source rules
are intentionally not restarted automatically. Start again explicitly. An SSH
host-key mismatch or unavailable OOBM is an error, never a reason to bypass pinning.

If the tab is missing, inspect `/opt/guacamole/data/capture-installation.json` and
cloud-init logs. If port refresh fails, inspect the host transport service and
the restricted SSH deployment. When no packets arrive, check actual source
traffic, tc counters, Ethernet80/eth21, owned Proxmox transport and `mirror0`.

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
Additional tests exercise real Linux tc rules in disposable namespaces and the
frontend against HTTP fixtures (port selection, start/switch/stop, disabled profile
and errors). These do not replace end-to-end Docker/Proxmox lab acceptance.

Primary references: [LinuxServer Wireshark](https://docs.linuxserver.io/images/docker-wireshark/),
[Selkies configuration](https://docs.linuxserver.io/selkies/user-guide/configuration/),
[OVS bundles](https://www.openvswitch.org/support/dist-docs/ovs-ofctl.8.txt).

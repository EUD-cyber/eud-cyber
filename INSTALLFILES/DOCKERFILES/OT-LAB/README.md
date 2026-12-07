# OT exercise files

These are optional, manually started training stacks. Fresh OT-SRV01 and
AppSrv01 installations download their files into `/opt/ot-lab/` from the exact
Git commit used by the installer, verify checksums, and validate Compose syntax.
They do **not** pull the OT images, build images or start containers. Each stack
has `restart: "no"`; a VM restart leaves the exercises stopped.

| Folder | Host | Purpose / default data-network port |
|---|---|---|
| OT-WATER-TANK | OT-SRV01, 192.168.3.20 | Synthetic tank; Modbus TCP 502 |
| OT-COOLING | OT-SRV01 | Synthetic cooling loop; Modbus TCP 1502 |
| OT-OPENPLC | OT-SRV01 | Separate OpenPLC v4 runtime; Editor API 8443, optional project Modbus 5020 |
| OT-FUXA | AppSrv01, 192.168.2.25 | Browser HMI on 1881; configure its devices/tags manually |
| OT-HMI | AppSrv01 | Ready-made read-only tank/cooling display on 1882; availability/change logs |
| OT-MQTT | AppSrv01 | Anonymous training broker on 1883 |
| OT-NODERED | AppSrv01 | Browser flow editor on 1880; flows are initially empty |
| OT-PROCESS | Both | Shared simulator source and command-line Modbus client |

Read the README inside each folder before starting it. The tank and cooling
applications simulate a process; they are **not OpenPLC programs**. OpenPLC is a
separate exercise requiring a compatible desktop Editor and your own project.
No proprietary PLC software or physical process is required for the simulators.

## First exercise: traffic across LAN2 and LAN3

On OT-SRV01:

```bash
cd /opt/ot-lab/OT-WATER-TANK
sudo docker compose up -d --build
sudo docker compose logs --tail 20
```

On AppSrv01:

```bash
python3 /opt/ot-lab/OT-PROCESS/client.py --host 192.168.3.20
python3 /opt/ot-lab/OT-PROCESS/client.py --host 192.168.3.20 --write 2 700
```

Repeat the read to see the tank value approach its new target. Reading and
writing use TCP 502 through OPNsense, between LAN2 and LAN3. Capture the selected
AppSrv or OT switch port in the CyberLab Wireshark page; use display filter
`modbus || tcp.port == 502`. Capture availability depends on your network mode.
Stop the tank afterwards with `sudo docker compose down` in its folder.

For a visual HMI start FUXA on AppSrv01, open `http://192.168.2.25:1881`, add a
Modbus TCP device for `192.168.3.20:502`, unit 1, and map holding registers using
the tank README. This HMI setup is manual; no dashboard is imported automatically.
For an immediately usable visual demo instead, start OT-HMI on AppSrv01 with
`sudo docker compose up -d --build` in `/opt/ot-lab/OT-HMI` and open
`http://192.168.2.25:1882`. It reads the running simulators, displays process
changes/offline states, and emits logs. Wazuh alert construction remains a student
exercise; no rules are supplied or activated. See [OT-HMI setup](../OT-HMI/README.md).
For telemetry, start MQTT on AppSrv01 and start a simulator with
`MQTT_HOST=192.168.2.25 sudo -E docker compose up -d --build` (or use
`sudo env MQTT_HOST=192.168.2.25 docker compose up -d --build`). Node-RED can
subscribe to `cyberlab/ot/#` with its built-in MQTT input and Debug nodes.

## Existing VMs / manual download

Run on the intended Ubuntu host with Docker and Compose already installed:

```bash
curl -fL --retry 3 \
  https://raw.githubusercontent.com/EUD-cyber/eud-cyber/main/INSTALLFILES/DOCKERFILES/OT-LAB/ot_assets.py \
  -o /tmp/cyberlab-ot-assets.py
# Review the downloaded helper, then choose ONE host role:
sudo python3 /tmp/cyberlab-ot-assets.py --role ot    # OT-SRV01
# sudo python3 /tmp/cyberlab-ot-assets.py --role app # AppSrv01
```

`main` is resolved once to a commit; every asset is downloaded from that commit
and checked against its catalog. Use `--ref <40-character-commit>` for a repeatable
version. `.assets.json` records installed files. Re-running skips identical files
and updates unchanged managed files. Edited or unowned files are preserved and
cause a clear error: back up your changes and resolve the conflict before retrying.
Failed downloads/checksums are rejected before existing exercise files are replaced.
The helper never runs Docker. Existing `/opt/ot-lab/README.md` is preserved; this
index is downloaded as `EXERCISES.md`. No VM reinstall is needed for file updates.

## Operation and scope

Use the defaults on the documented hosts; change `OT_BIND_IP` or `IT_BIND_IP`
when using different lab addresses. Ports bind only that data-network IP, not
OOBM. Do not change Proxmox access-port VLAN tags; LAN3 is VLAN300 under SONiC.
Allow the exercise ports in your lab firewall when using a stricter policy.

These services include unauthenticated lab control interfaces. Keep them inside
the isolated training networks; stop them when finished. Run one or two stacks
at a time on Mini. Images are pinned by digest in Compose/Dockerfile; see
`images.json`. An explicit initial `up` downloads/builds them, requiring internet
access. Named volumes retain HMI/flow/runtime data on `down`; `down --volumes`
deletes that stack's saved data. Simulator state always resets on restart.

The Modbus exercises cover observation, register changes, process consequences
and segmentation. They do not model physical safety or certify industrial behavior.
Record your source/destination, packet evidence, change, observed effect and
restoration. Curriculum mapping and difficulty labels can be added after review.

## Maintaining this catalog

After changing any delivered file, regenerate `catalog.json` with
`python3 INSTALLFILES/DOCKERFILES/OT-LAB/ot_assets.py --write-catalog`, run the OT
tests, and commit all changes together. Deploy from a published, clean checkout:
unpushed or uncommitted asset changes cannot be fetched by a guest from GitHub.
Image digest changes require review and container smoke tests.

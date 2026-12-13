# LOG-011.04 · Correlate a lab incident timeline

**Exercise code:** LOG-011.04 · **Difficulty:** 04 — Medium / hard.

## Lab requirements

- Wazuh; Kali01 or MrNobody; VulnSrv01 with SSH, a web service/access log and an enrolled agent. OPNsense; OVS or SONiC with the required lab LANs.
- Wireshark on Kali for packet evidence. Optional IDS evidence needs AppSrv01/Suricata and a configured capture point.

## CyberLab preparation

### Required components and network

OPNsense, GuacVM, Wazuh, VulnSrv01 and Kali01 (or MrNobody for the stated client actions). Use data-network addresses for exercise traffic; Wazuh defaults to192.168.2.20 and VulnSrv01 to192.168.1.20. Preserve OOBM management.

### Setup before starting

Wait for VM first boot/cloud-init and actual Wazuh services to finish. On VulnSrv01 verify `systemctl is-active ssh` and manually install/enroll a compatible Wazuh agent using the current dashboard wizard and the agent guide linked below. Check `systemctl is-active wazuh-agent`. The lab installer does not automatically enroll student endpoints or activate student rules.

### Ready check and reset

Record UTC time on both hosts (`date -u`), generate one deliberate failed SSH login and locate it locally and in Wazuh with correct host/agent identity. A green agent alone is insufficient. ML additionally needs matching detector files/plugins and source events; FIM needs the dedicated monitored test directory. Stop generators and remove only your own test inputs/rules afterwards.

Also prepare the lab web service and its access log before the web-event step. ### Required components and network

OPNsense, GuacVM, Kali01/02 and one selected VulnSrv. Use the VulnSrv data-network address, not its OOBM IP; defaults are VulnSrv01 192.168.1.20 or VulnSrv02 192.168.2.21. Permit only the intended test flow through OPNsense when crossing LANs.

### Setup before starting

On the VulnSrv check `sudo docker version` and `sudo docker compose version`. Start the prepared Juice Shop project from `/opt/juiceshop` with `sudo docker compose up -d` only if it is not already running. If files are missing, use the complete download block in the Juice Shop guide below. On Kali check `curl`, browser DevTools and your reviewed proxy tool; configure the proxy browser before using it. Optional tools are not implied by VM deployment.

### Ready check and reset

From Kali, open `http://<VulnSrv-LAN-IP>:3010` and save a normal response; confirm the project with `sudo docker compose ps` on the server. Create synthetic training accounts. Resolve listening/routing/DNS failures before any challenge. Stop only your own project when done; do not remove shared volumes.

[Exercise library](../../../README.md)

## Purpose and preparation

Build an evidence-based timeline from fresh, controlled lab activity. Use Kali
or MrNobody, VulnSrv01, a lab web service, Wazuh and optionally AppSrv01 Suricata.
Complete the [log chain](../LOG-004.02/README.md),
[web proxy](../../APPSEC/APPSEC-003.02/README.md) and [capture](../../NETSEC/NETSEC-001.01/README.md) preparation.
Each sensor must actually see the selected traffic. Mirroring one switch port
does not automatically expose every LAN or every stage of this exercise.

Record actual LAN addresses, agent IDs, clocks, UTC offsets and configured log
inputs. Choose a unique exercise marker, such as `timeline-team1-01`, and a
ten-minute observation window. Do not import the repository's historical 4.x
log dataset into the current 5.x deployment without adapting and validating it.

## Tasks

1. Start a scoped capture and the required web service. Record a quiet baseline.
2. From the client scan only the selected server and two instructor-approved
   service ports. Save the command, output and UTC time; a scan is an observation,
   not proof that the service was exploited.
3. Request an ordinary web page and a nonexistent URL containing your marker.
   Save HTTP status and find both requests in the web access log.
4. Make one failed SSH login and one successful lab login to VulnSrv01. Run
   `sudo /usr/bin/true` in the successful session. Record each action's UTC time.
5. Locate the corresponding packets, local logs, Wazuh documents and any
   Suricata events. Discover actual 5.x fields from documents. An unalerted
   access-log request may need a configured input before it appears in Wazuh.
6. Join evidence by time, source/destination, user and marker. Identify uncertainty
   from clock offsets, NAT, encrypted SSH, ingestion delay and missing sensors.
7. Give another student only the evidence. Ask them to reconstruct the sequence,
   separating confirmed actions, hypotheses and unsupported conclusions.

## Evidence and cleanup

Submit a table with UTC time, action, actor, target, sensor, document/packet
reference and confidence. Include at least one event visible locally but absent
from a sensor, with a reason or a concrete next diagnostic step. Preserve raw
evidence as well as screenshots. Stop capture/mirroring and temporary services;
remove exercise markers only after exporting relevant logs.

Source inspiration: [IU endpoint and log analysis](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-4/dag-1/endpoint-security-log-analyse.md).

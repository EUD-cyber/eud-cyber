# LOG-004.02 · Follow one event from Ubuntu to Wazuh

**Exercise code:** LOG-004.02 · **Difficulty:** 02 — Easy / medium.

## Lab requirements

- Wazuh; VulnSrv01 (Ubuntu); Kali01 or MrNobody as the test client. OPNsense; OVS or SONiC with the required lab LANs.
- Install/enrol a compatible Wazuh agent on VulnSrv01. The SSH anomaly task additionally requires its detector/plugin setup.

## CyberLab preparation

### Required components and network

OPNsense, GuacVM, Wazuh, VulnSrv01 and Kali01 (or MrNobody for the stated client actions). Use data-network addresses for exercise traffic; Wazuh defaults to192.168.2.20 and VulnSrv01 to192.168.1.20. Preserve OOBM management.

### Setup before starting

Wait for VM first boot/cloud-init and actual Wazuh services to finish. On VulnSrv01 verify `systemctl is-active ssh` and manually install/enroll a compatible Wazuh agent using the current dashboard wizard and the agent guide linked below. Check `systemctl is-active wazuh-agent`. The lab installer does not automatically enroll student endpoints or activate student rules.

### Ready check and reset

Record UTC time on both hosts (`date -u`), generate one deliberate failed SSH login and locate it locally and in Wazuh with correct host/agent identity. A green agent alone is insufficient. ML additionally needs matching detector files/plugins and source events; FIM needs the dedicated monitored test directory. Stop generators and remove only your own test inputs/rules afterwards.

## Purpose and requirements

Prove collection before interpreting alerts. Use VulnSrv01, a compatible enrolled
Wazuh agent, Wazuh and a Kali/MrNobody client. Install/enroll the agent explicitly;
its presence is not implied by VM deployment. This exercise prepares you for the
[SSH anomaly detector](../LOG-001.05/README.md).

## Tasks

1. Record hostname, LAN IP, agent identity, time zone and current UTC time.
   Compare the Ubuntu clock with Wazuh before correlating timestamps.
2. Locate the actual SSH log source. Try `sudo journalctl -u ssh --since '10 minutes ago'`
   and check whether `/var/log/auth.log` exists. Do not assume both are enabled.
3. From the client make one deliberate failed SSH login to the server's LAN IP,
   then one successful login using your lab account. Record exact timestamps.
4. Find both events locally. Identify source address, account and outcome.
5. Inspect the agent's configured inputs and its own runtime log/status. Find
   the corresponding ingested events in Wazuh Threat Hunting. Inspect an actual
   event to discover field names in this installed 5.x version; do not copy 4.x
   queries or rule IDs blindly. If an event is absent, determine whether the
   gap is generation, local logging, collection, transport, decoding or indexing.
6. Generate one harmless sudo action, e.g. `sudo /usr/bin/true`. Can you trace it
   through the same chain? Distinguish an ingested event from a raised alert.

## Evidence and finish

Submit three event rows: local time/UTC, source, actor, action, local proof,
agent input, Wazuh document and observed rule/decoder if present. Explain any
missing stage. Do not change server-wide rules simply to force a screenshot.
Leave no repeating login script running. Agent removal is not required.

Inspired by [IU standard logs](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-3/dag-1-session-1/opgave0.md)
and [IU Wazuh log sources](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-3/dag-1-session-2/opgave5.md),
adapted to CyberLab. No complete source-course reproduction or automatic
curriculum mapping is provided.

# DEFSEC-001.04 · IPS helper

**Exercise code:** DEFSEC-001.04 · **Difficulty:** 04 — Medium / hard.

## Lab requirements

- Kali01/02; a selected private target VM; AppSrv01/Suricata or an explicitly configured OPNsense sensor. OPNsense; OVS or SONiC with the required lab LANs.
- Configure actual traffic visibility. IPS additionally requires an inline blocking path; a passive mirror is insufficient.

## CyberLab preparation

### Required components and network

Kali and the private lab target plus AppSrv01 for the supplied container sensor, or an explicitly configured OPNsense sensor. Select the actual capture point; a container on an ordinary NIC cannot automatically see every switched conversation.

### Setup before starting

Inspect `/opt/suricata` if prepared; otherwise retrieve the entire `INSTALLFILES/DOCKERFILES/SURICATA` folder via the guest repository clone method. Change the recipe’s hardcoded ens18 to the verified interface from `ip -br link`; review HOME_NET, rule paths and log mounts in the actual YAML. Supply mirroring where needed and validate the installed sensor configuration before starting it. No default inline IPS or Wazuh forwarding is assumed.

### Ready check and reset

Start the reviewed Compose project, check its container/log status, then generate one known bounded request and find the corresponding capture/event at that sensor. If it sees no packets, fix visibility before rule testing. Stop the sensor/test traffic and restore temporary mirroring/configuration when finished.

- **IPS helper:** [testips.sh](../../../../INSTALLFILES/TESTFILES/testips.sh) is downloaded
  to Kali's `~/Desktop/IPS`. It contains external targets. Read it and select
  approved exercise destinations; use local Juice Shop/DVWA for private-lab tests
  where applicable. A scan result does not prove IDS/IPS detection.

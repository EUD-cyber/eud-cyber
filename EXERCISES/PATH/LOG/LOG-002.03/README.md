# LOG-002.03 · Suricata IDS

**Exercise code:** LOG-002.03 · **Difficulty:** 03 — Medium.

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

## Visibility before detection

1. On AppSrv01 compare `ip -br link` with the recipe's configured interface.
   Correct the exercise copy before starting it; do not assume `ens18` exists.
2. Capture known traffic at the proposed sensor interface and prove it arrives.
   A sensor sharing a VLAN does not automatically see other VMs' unicast flows.
3. Generate one bounded lab request matching an enabled test rule. Find the
   corresponding actual Suricata event and record signature, flow and time.
4. Compare routed LAN1→LAN2 traffic with same-VLAN traffic between two endpoints.
   Explain which paths pass OPNsense and which require another observation point.
5. Compare passive IDS with an explicitly configured inline IPS exercise. An IDS
   alert or mirrored packet does not prove a block; verify the request outcome
   and relevant firewall/IPS evidence. Validate installed NIC/engine support.
6. Optional: collect the real sensor output into Wazuh and develop/test your own
   correlation. Do not assume a running agent supplies network-sensor coverage.

Deliver a sensor-placement diagram, traffic proof and detection/blocking test
matrix. Restore rules/interfaces and stop the exercise container.
Source inspiration: [IU IDS/IPS](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-3/dag-1-session-3/ids-ips.md).

- **Suricata:** AppSrv01 includes `/opt/suricata/docker-compose.yml`, configuration
  and rule files. Inspect the configured interface (`ens18` in the supplied
  recipe) against the actual guest before starting. Confirm the sensor really
  sees the selected traffic; sharing a LAN alone does not provide all unicast
  traffic. Start/stop from `/opt/suricata` with `docker compose up -d` / `down`.
  If absent, get [the Compose file](../../../../INSTALLFILES/DOCKERFILES/SURICATA/docker-compose.yml)
  and all three [configuration files](../../../../INSTALLFILES/DOCKERFILES/SURICATA/suricata).

To retrieve the optional nested configurations, clone the repository inside the
chosen guest, then copy only the desired folder. For example, on AppSrv01:

```bash
git clone --depth 1 https://github.com/EUD-cyber/eud-cyber.git ~/cyberlab-exercises-repo
sudo mkdir -p /opt/suricata
sudo cp -a ~/cyberlab-exercises-repo/INSTALLFILES/DOCKERFILES/SURICATA/. /opt/suricata/
```

Inspect before starting; do not overwrite a working customized stack. Install
`git` first if absent. For repeatability, check out a reviewed commit instead of
using the changing branch tip.

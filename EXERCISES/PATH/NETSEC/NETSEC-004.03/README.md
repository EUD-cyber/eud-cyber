# NETSEC-004.03 · ARP observation and controlled manipulation

**Exercise code:** NETSEC-004.03 · **Difficulty:** 03 — Medium.

## Lab requirements

- Kali01 on LAN1; AppSrv01 or the selected VulnSrv on LAN2. OPNsense; OVS or SONiC with the required lab LANs.
- Prepare the exercise service/policy. LAN3 extensions additionally need OT-SRV01 and an OPNsense LAN3 gateway; ARP needs two endpoints on the same VLAN.

## CyberLab preparation

### Required components and network

OPNsense, GuacVM, Kali01 on LAN1 and AppSrv01/VulnSrv02 on LAN2. If using LAN3, select OT-SRV01 and ensure OPNsense has the LAN3 gateway; Single OT-SRV01 does not reconfigure an existing firewall. SONiC access VLANs are100/200/300; normal OVS uses distinct bridges. Kali02 has only its intended LAN1 data connection.

### Setup before starting

Record `ip -br addr`, `ip route` and `ss -lnt` on the guests. Choose an already listening lab service or start a dedicated public test folder on AppSrv with `python3 -m http.server 8088 --bind <AppSrv-LAN-IP> --directory <absolute-test-folder>`. Port8088 is created manually for the exercise. Export OPNsense configuration before changes and keep a working local/OOBM administrator path.

### Ready check and reset

From the test client run `curl --max-time 5 http://<AppSrv-LAN-IP>:8088/` if using that temporary service, and verify an intended positive baseline. DNS tasks additionally require a lab-only Unbound host override and `dig`; ARP tasks require two assigned endpoints on the same VLAN. Do not begin policy manipulation until addressing, service and routing work. Stop temporary servers and restore only your exercise rules afterwards.

[Exercise library](../../../README.md)

## Purpose and preparation

Use Kali and VulnSrv01 in a dedicated instructor-approved test VLAN. Both must
share the same broadcast domain. Keep OOBM and other students outside the test.
Use the [network exercise](../NETSEC-002.02/README.md) to record actual cabling and VLANs.
No additional VM is required, but a separate temporary test VLAN is manual setup.

Record the genuine client, target and gateway MAC addresses from trusted
consoles. Save `ip neigh` and a baseline ping/capture. Choose one harmless target
pair and a short test duration; prepare console access and an immediate stop.

## Tasks

1. Capture `arp or icmp` on the test client and, where available, mirror the
   corresponding switch port. Compare ARP requests/replies with neighbor entries.
2. Explain which Ethernet destination carries a same-subnet packet and a packet
   to another subnet. Identify evidence rather than relying on a diagram alone.
3. In the isolated VLAN, use an instructor-reviewed ARP tool to advertise a
   deliberately incorrect mapping for the chosen test peer only. Record the
   exact scope, command, tool version and start/stop times. Install missing tools
   manually from the distribution; do not run a broad discovery/poisoning preset.
4. Observe changed mappings, reachability and packet destinations. State whether
   forwarding was enabled and whether the effect was interruption or interception.
   Do not collect unrelated traffic or use real credentials.
5. Stop the tool, restore genuine neighbor resolution and prove baseline traffic
   works. On one test client, install a temporary static neighbor entry for the
   selected peer and repeat the scoped test. Record what this does and does not
   protect; static entries do not scale into a general network defense.
6. Compare endpoint protection with switch inspection features. Treat dynamic
   ARP inspection as a capability to verify in the installed SONiC build, not a
   supplied or automatically enabled CyberLab control.

## Evidence and cleanup

Submit before/during/after neighbor tables and captures with genuine/spoofed
MACs identified. Remove only your temporary static entry, stop manipulation and
forwarding changes, restore original VLAN membership and verify both directions.
Keep the management interface untouched throughout.

Source inspiration: [IU network tasks](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-2/GNS3-%C3%B8velser.txt).

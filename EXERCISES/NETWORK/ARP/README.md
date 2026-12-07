# ARP observation and controlled manipulation

[Exercise library](../../README.md)

## Purpose and preparation

Use Kali and VulnSrv01 in a dedicated instructor-approved test VLAN. Both must
share the same broadcast domain. Keep OOBM and other students outside the test.
Use the [network exercise](../README.md) to record actual cabling and VLANs.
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

# Network segmentation

- **OVS / SONiC / OPNsense:** test same-LAN connectivity, routing across LANs,
  then change lab firewall rules and compare pass/block evidence. SONiC spare-port
  VLAN changes and descriptions are documented in the [switch guide](../../INSTALLFILES/SONIC/README.md).
  LAN3/OT uses VLAN300 in SONiC or its own OVS bridge. The initial lab rules allow
  cross-LAN communication and internet egress; tighten them as an exercise.

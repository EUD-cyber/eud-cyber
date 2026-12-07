# Network segmentation

## Map, restrict and verify

Use Kali01/02 and the actual selected VM inventory. Start with a bounded
private-lab discovery of LAN1/LAN2 and compare results with the topology. If
authorized for the whole lab subnet, `nmap -sn 192.168.1.0/24` and the LAN2
equivalent are examples; target only the exercise systems. Then perform a small
service scan of one selected VulnSrv, e.g. ports22/80/3010/3020. Record results,
tool options, target list and timestamps. Do not scan internet targets.

1. Explain which expected hosts/services are absent and whether a host-down
   result proves absence. Confirm selected services independently.
2. From Kali on LAN1 reach a selected LAN2 service through OPNsense. Document
   IP/subnet, route and firewall evidence; Kali02 does not need a second LAN NIC.
3. Add a reversible lab rule limiting that specific flow and repeat the same
   test. Distinguish reject/drop, application errors and DNS problems.
4. Optional LAN3 extension: permit only required Modbus access from the HMI
   host to OT-SRV01. Prove an allowed client works and a disallowed client fails.
5. In SONiC mode compare VLAN membership with the endpoint IP configuration.
   An access port's VLAN is set on the switch, not by guessing from the VM IP.

Deliver an inventory/port table and before/after policy evidence. Restore the
lab policy and stop scans/captures. Source inspiration:
[IU network scanning](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-4/dag-1/network-security-scanning.md).

- **OVS / SONiC / OPNsense:** test same-LAN connectivity, routing across LANs,
  then change lab firewall rules and compare pass/block evidence. SONiC spare-port
  VLAN changes and descriptions are documented in the [switch guide](../../INSTALLFILES/SONIC/README.md).
  LAN3/OT uses VLAN300 in SONiC or its own OVS bridge. The initial lab rules allow
  cross-LAN communication and internet egress; tighten them as an exercise.

## Further exercises

- [ARP observation and controlled manipulation](ARP/README.md)
- [Service publication and zone policy](SERVICE-PUBLISHING/README.md)
- [DNS filtering and firewall policy](../DNS-FILTERING/README.md)

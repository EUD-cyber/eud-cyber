# NETSEC-002.02 · Network segmentation

**Exercise code:** NETSEC-002.02 · **Difficulty:** 02 — Easy / medium.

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
  VLAN changes and descriptions are documented in the [switch guide](../../../../INSTALLFILES/SONIC/README.md).
  LAN3/OT uses VLAN300 in SONiC or its own OVS bridge. The initial lab rules allow
  cross-LAN communication and internet egress; tighten them as an exercise.

## Further exercises

- [ARP observation and controlled manipulation](../NETSEC-004.03/README.md)
- [Service publication and zone policy](../NETSEC-005.03/README.md)
- [DNS filtering and firewall policy](../NETSEC-003.03/README.md)

# SONiC capture: current NET-05 implementation and earlier research

## Current implementation

NET-05 sprint 1 adds a dedicated **Ethernet80 / net21 / eth21** monitor port,
fixed OVS monitor transport, and an isolated browser Wireshark on GuacVM.
See [capture installation and acceptance](../CAPTURE/README.md).

The manual lab test verified Linux `tc` software mirroring inside the SONiC VM
and packet delivery to browser Wireshark after fixed OVS forwarding was added.
Native SPAN displayed `active` but did not produce the expected captured ICMP.
Do not treat that status as verification of native VS packet mirroring.
Installation does not start a source mirror. NET-05 now includes a Packet Capture
tab with all 20 data ports, live descriptions/VLANs, VM attachment labels and
RX/TX/both controls. Its restricted SSH endpoint manages only owned software
mirror filters; Proxmox provides fixed monitor transport. See the capture README
for installation, upgrade and lab acceptance steps.

## Earlier research (superseded topology)

The remaining notes preserve the earlier proposal. Its Ethernet8 destination
and extra analysis VM are not the current design; all 20 data ports are retained.

Status: documentation research and a future lab test, not enabled by the port
helper. Normal forwarding between Kali01 and OPNsense has been reported working;
actual mirrored packets have not been verified on image `202605.1293322-5febf156d`.

## Proposed capture path

```text
OPNsense -- SW_LAN1_Eth0 -- SONiC -- SW_LAN1_Eth4 -- Kali01
                            |
                       mirror destination Ethernet8
                            |
                       SW_LAN1_Eth8
                            |
                  dedicated capture NIC on an analysis VM
                            |
                  Wireshark desktop through Guacamole
```

Guacamole displays the analysis VM's desktop (RDP/VNC); Wireshark runs on that VM.
Use a separate OOBM management NIC to reach the desktop. The capture NIC does not
need an IP address for passive Ethernet capture. Keep it separate from normal
lab forwarding. Wireshark needs capture permission and promiscuous mode to
receive frames addressed to other endpoints.

## Verified upstream documentation and CLI

The upstream SONiC port-mirroring design describes local SPAN and remote ERSPAN,
with ingress, egress or both directions. For this single-host lab, start with
local SPAN to a dedicated Ethernet8 destination, not an ERSPAN tunnel.

The `sonic-utilities` **202605 branch implementation** defines this command form:

```bash
sudo config mirror_session span add LAB_SPAN Ethernet8 Ethernet0 both
```

Arguments after the name are **destination, source, direction**. An older example
in the high-level design places `add` before `span`; use the installed CLI's help
as the deciding reference. The installed image may pin an older utilities commit
than the current branch. Before applying any mirror configuration, inspect:

```bash
config mirror_session --help
config mirror_session span add --help
show --help
```

The branch validates that the destination is not a routed interface, VLAN member
or port-channel member. Source and destination must differ, and existing mirror
bindings can conflict. The currently unused Ethernet8 still has an example
routed address in the original image, so it must be prepared before this example
can be used. Do not remove addressing from management `eth0`.

Control-plane command availability or an active session is insufficient evidence
that the VS data plane copies packets. The image's unavailable ZTP feature does
not determine whether SPAN is supported. Confirm real capture before integrating
it into ZTD or presenting it as a working teaching feature.

## Acceptance test when the port work is complete

1. Add a dedicated cable/NIC for Ethernet8 and an analysis VM capture interface.
2. Record current VLAN, routed-interface and mirror configuration. Check local
   help/capabilities and prepare the unused mirror destination.
3. Configure one source first (Ethernet0, both directions). Generate a short ICMP
   exchange between Kali01 and OPNsense; record the endpoint IPs and timestamps.
4. Open Wireshark through the analysis VM's Guacamole desktop, choose the capture
   NIC and confirm the same ARP/ICMP frames. Compare source/destination MACs and
   direction with the original traffic. Capturing multiple sources in both
   directions can produce duplicates and must be explained in the exercise.
5. Confirm the original ping still works and that OOBM remains reachable. If no
   packets appear, check source/destination links, session state, capture
   permissions, promiscuous mode and VM NIC filtering before claiming support.
6. Remove the test session after capture:

   ```bash
   sudo config mirror_session remove LAB_SPAN
   ```

   Verify that new mirrored packets cease. Save configuration only when the
   intended final state has been confirmed.

This work does not introduce a mirror GUI or a new packet-analysis service.
The future portal help should link to the analysis desktop and document how to
select source, destination and direction with the installed switch CLI.

## Primary sources

- [SONiC port-mirroring design](https://github.com/sonic-net/SONiC/blob/master/doc/port-mirroring/SONiC_Port_Mirroring_HLD.md)
- [202605 CLI implementation: span_add, validate_mirror_session_config](https://github.com/sonic-net/sonic-utilities/blob/202605/config/main.py)
- [Wireshark Ethernet capture and monitor ports](https://wiki.wireshark.org/CaptureSetup/Ethernet)
- [Guacamole desktop interface](https://guacamole.apache.org/doc/gug/using-guacamole.html)

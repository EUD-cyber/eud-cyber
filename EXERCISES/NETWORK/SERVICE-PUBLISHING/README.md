# Publish a service with a zone policy

[Exercise library](../../README.md)

## Purpose and preparation

Use OPNsense, an existing Docker web service on AppSrv01 or VulnSrv02 and a
separate lab client on an instructor-approved ingress network. LAN2 can be the
server zone; document that it is shared unless explicitly isolated. LAN3 remains
the OT zone. A second firewall VM is not required for this adaptation.

Record actual interfaces, addresses, listening ports and current firewall rules.
Export the OPNsense configuration. Preserve OOBM access and use a harmless web
service. This exercise changes OPNsense NAT, not the GuacVM web-connection NAT.
Keep the test private; do not publish vulnerable services on the public Internet.

## Tasks

1. Draw client -> OPNsense ingress address -> internal service. Prove the service
   works locally before changing NAT. Check host/container listening addresses.
2. Define a traffic matrix before implementation: approved client to published
   web port allowed; client to service SSH denied; server to selected internal
   client denied; required DNS/update egress explicitly considered.
3. Add a source-restricted port forward on the intended ingress interface and
   the necessary matching firewall permission. Document destination translation,
   return path, rule order and automatic rules created by the UI.
4. Test from the actual ingress client, not only inside the server VLAN. Compare
   packet tuples before/after NAT and firewall logs. Treat hairpin reflection as
   a separate case rather than proof of external ingress.
5. Test every allowed and denied matrix row with a new connection. A timeout is
   not enough: identify the matching rule/log or the next point needing capture.
6. Reduce excessive egress permission for the chosen server only. Retest the
   explicitly required functions and explain where same-VLAN traffic bypasses
   OPNsense. For stronger isolation, design a dedicated VLAN as an extension.

## Evidence and cleanup

Submit the topology, rule/NAT diff, original and translated tuples, completed
matrix and one rejected request. Remove only exercise forwards/rules, stop the
temporary service and verify the original environment. Do not erase all states
or repurpose OT/OOBM to make the test pass.

Source inspiration: [IU service publication and DMZ](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-2/GNS3-%C3%B8velser.txt).
Reference: [OPNsense NAT](https://docs.opnsense.org/manual/nat.html).

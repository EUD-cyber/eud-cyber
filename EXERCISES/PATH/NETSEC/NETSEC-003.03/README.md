# NETSEC-003.03 · DNS filtering and firewall policy

**Exercise code:** NETSEC-003.03 · **Difficulty:** 03 — Medium.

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

Use OPNsense Unbound, a Kali client and an existing lab web service. Record the
client's resolver, gateway and actual service IP/port. Back up OPNsense before
changing rules. Keep the OOBM management path available.

Create an instructor-approved lab-only hostname such as `web.lab.test` pointing
to the service. In the installed OPNsense UI, inspect Unbound host overrides and
the available blocklist/policy features. Enable only the feature needed for this
test; do not download an unreviewed Internet-wide blocklist as a prerequisite.
Install `dig` on the test client if absent using its distribution package manager.

## Tasks

1. Resolve the name explicitly against OPNsense with
   `dig @GATEWAY_IP web.lab.test`. Record the answer, TTL and response code.
   Open the service and save a successful baseline request.
2. Add a policy blocking this name. Flush only the relevant client/resolver cache
   or wait for its TTL. Repeat resolution and the application request. Record
   whether the policy returns NXDOMAIN, a sinkhole address or another result.
3. Test direct-IP access where the service supports it; use an explicit Host
   header if required. Explain why DNS failure alone may not stop connections.
4. With instructor approval, compare another reachable resolver. A private
   `.test` override will normally be absent there: that is not proof of filtering.
   For an alternate-resolver bypass test, configure the same lab record on a
   second lab resolver first. Do not infer bypass from an unrelated public name.
5. Add a narrowly scoped OPNsense rule preventing that client's direct access
   to the test service IP/port. Place it according to actual interface direction
   and rule order. Retest name resolution and connections separately; account
   for existing states when testing a policy change.
6. Explain encrypted DNS, cached answers, shared hosting and changing IPs as
   limits of the tested controls. Do not claim the lab rules solve every case.

## Evidence and cleanup

Submit a matrix of DNS response, destination IP, connection result and matched
firewall rule for each case. Include captures or logs to support the explanation.
Restore resolver/client settings, remove exercise overrides/rules and verify
the baseline again. Do not clear all firewall states or change other teams' DNS.

Source inspiration: [IU DNS filtering tasks](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-4/dag-3/opgaver.md).
Configuration reference: [OPNsense Unbound](https://docs.opnsense.org/manual/unbound.html).

# DNS filtering and firewall policy

[Exercise library](../README.md)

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

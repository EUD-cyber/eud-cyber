# NETSEC-008.04 · Evidence-based network security audit

**Exercise code:** NETSEC-008.04 · **Difficulty:** 04 — Medium / hard.

## Purpose

Control/evidence matrix, reproducible tests, audit findings and a scoped conclusion. This is an authored lab guide awaiting instructor/lab validation. No new VM, scanner, policy or detector is installed by publishing this page.

## Lab requirements

- Kali01 on LAN1; AppSrv01 or the selected VulnSrv on LAN2. OPNsense; OVS or SONiC with the required lab LANs.
- Prepare the exercise service/policy. LAN3 extensions additionally need OT-SRV01 and an OPNsense LAN3 gateway; ARP needs two endpoints on the same VLAN.

## CyberLab preparation

### Required components and network

Select OPNsense, Kali01 on LAN1 and AppSrv01 on LAN2. Record actual data-network IPs (defaults 192.168.1.100 and 192.168.2.25); keep OOBM management available. SONiC mode uses VLAN100/200; ordinary OVS uses the separate LAN bridges. Export OPNsense configuration through System > Configuration > Backups before policy changes. Do not change Proxmox management, WAN or shared OOBM rules. Use only read-only inspection until an approved retest requires the temporary service from the change exercise. The instructor supplies or agrees a short lab policy/standard requirement set with version and scope. No compliance scanner or complete industry certification is assumed.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Required knowledge and preceding exercises

Network topology, traffic matrices, control requirements and change evidence.

- [Network change with acceptance tests and rollback](../NETSEC-007.03/README.md)

## Tasks

1. Translate five agreed requirements into controls, expected evidence and repeatable tests. Separate a configuration screenshot from a demonstrated enforcement result.

2. Sample actual interface/VLAN assignments, management exposure, ingress/egress policy, logging and one change record. Record source, time and version for each observation.

3. Use scoped positive/negative traffic tests for at least two controls. Mark untested controls as not tested; missing evidence is not automatically a failure or a pass.

4. Write findings with requirement, condition, evidence, impact, recommendation and retest. Distinguish nonconformity, observation and improvement suggestion.

5. Peer-review the evidence and issue an audit report with scope limits, owners and follow-up criteria. Do not claim whole-standard compliance from this sample.

## Evidence and acceptance

Control/evidence matrix, reproducible tests, audit findings and a scoped conclusion. Report actual results, uncertainty and unavailable prerequisites separately. A published guide is not a passed lab test.

## Cleanup

Restore only temporary test services/rules you added; audit evidence remains unchanged.

## Sources

[Technical reference](https://docs.opnsense.org/manual/firewall.html). These are independently authored lab tasks; use the reference for actual version requirements. Goal wording and exact Hx/subject links are shown in the portal metadata; alignment is partial, not certification.

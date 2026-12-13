# DEFSEC-006.03 · BYOD risk, compliance and staff guidance

**Exercise code:** DEFSEC-006.03 · **Difficulty:** 03 — Medium.

## Purpose

BYOD/MDM requirements matrix, risk/zone design, staff guide and peer-training feedback. This is an authored lab guide awaiting instructor/lab validation. No new VM, scanner, policy or detector is installed by publishing this page.

## Lab requirements

- Kali01 on LAN1; AppSrv01 or the selected VulnSrv on LAN2. OPNsense; OVS or SONiC with the required lab LANs.
- Prepare the exercise service/policy. LAN3 extensions additionally need OT-SRV01 and an OPNsense LAN3 gateway; ARP needs two endpoints on the same VLAN.

## CyberLab preparation

### Required components and network

Select OPNsense, Kali01 on LAN1 and AppSrv01 on LAN2. Record actual data-network IPs (defaults 192.168.1.100 and 192.168.2.25); keep OOBM management available. SONiC mode uses VLAN100/200; ordinary OVS uses the separate LAN bridges. Export OPNsense configuration through System > Configuration > Backups before policy changes. Do not change Proxmox management, WAN or shared OOBM rules. This is a strategy/tabletop exercise using an existing Kali/Ubuntu guest as a synthetic unmanaged endpoint. It does NOT require Android, a physical phone, MDM or MobSF. Draw the proposed BYOD zone first; do not attach personal devices or add LAN4 to the live lab. Use an optional existing temporary service from the network-change exercise only for a narrowly approved access-policy demonstration.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Required knowledge and preceding exercises

Endpoint policies, identity lifecycle, user privacy and separation of technical and organizational controls.

- [Verify an endpoint policy with positive and negative tests](../DEFSEC-005.03/README.md)

## Tasks

1. Compare corporate-owned and personal-device scenarios: data, identity, enrollment, minimum posture, support, consent/privacy, lost device and offboarding.

2. Build a requirements/evidence matrix for a proposed MDM strategy. Mark each capability as lab-demonstrated, supplier evidence needed or not tested. Do not claim remote wipe or device-owner control without an actually supported platform.

3. Design least-access connectivity and a quarantine/recovery process. Optionally demonstrate one positive/negative firewall case with the synthetic endpoint, clearly separating it from MDM enforcement.

4. Write a short staff guide and run a five-minute peer training: permitted data, reporting a lost device, updates, access removal and support/escalation contacts.

5. Assess residual risk, proportionality and management decisions. Present a phased implementation/verification plan rather than claiming a complete deployed BYOD programme.

## Evidence and acceptance

BYOD/MDM requirements matrix, risk/zone design, staff guide and peer-training feedback. Report actual results, uncertainty and unavailable prerequisites separately. A published guide is not a passed lab test.

## Cleanup

No real mobile enrollment, wipe or personal data. Remove only temporary firewall/service test changes.

## Sources

[Technical reference](https://www.cisecurity.org/controls). These are independently authored lab tasks; use the reference for actual version requirements. Goal wording and exact Hx/subject links are shown in the portal metadata; alignment is partial, not certification.

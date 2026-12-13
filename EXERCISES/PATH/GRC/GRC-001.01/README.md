# GRC-001.01 · Asset inventory and CIA impact

**Exercise code:** GRC-001.01 · **Difficulty:** 01 — Easy.

## Purpose

Verified asset table, CIA rationale, trust-boundary diagram and one risk statement. This is an authored lab guide awaiting instructor/lab validation. No new VM, scanner, policy or detector is installed by publishing this page.

## Lab requirements

- Kali01 on LAN1; AppSrv01 or the selected VulnSrv on LAN2. OPNsense; OVS or SONiC with the required lab LANs.
- Prepare the exercise service/policy. LAN3 extensions additionally need OT-SRV01 and an OPNsense LAN3 gateway; ARP needs two endpoints on the same VLAN.

## CyberLab preparation

### Required components and network

Select OPNsense, Kali01 on LAN1 and AppSrv01 on LAN2. Record actual data-network IPs (defaults 192.168.1.100 and 192.168.2.25); keep OOBM management available. SONiC mode uses VLAN100/200; ordinary OVS uses the separate LAN bridges. Export OPNsense configuration through System > Configuration > Backups before policy changes. Do not change Proxmox management, WAN or shared OOBM rules. This is an observation/documentation task. No scanning tool, GRC service or new VM is required. Select three actual lab services and use only read-only guest checks and the portal topology.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Required knowledge and preceding exercises

Virtual machines, services and the meanings of confidentiality, integrity and availability.

No preceding exercise is mandatory.

## Tasks

1. Record asset, owner, role, data type, actual address/zone, service dependencies and how you verified each entry. Separate physical host, VM, container and business service.

2. For each service describe a concrete confidentiality, integrity and availability impact using synthetic business data. Give a reasoned impact level, not just three unexplained numbers.

3. Draw trust boundaries and identify management versus process/user traffic. Include one unavailable optional component as absent, not as protected infrastructure.

4. Choose one asset and write a threat, weakness, consequence and candidate control. Explain which facts were observed and which business assumptions need an owner to confirm.

## Evidence and acceptance

Verified asset table, CIA rationale, trust-boundary diagram and one risk statement. Report actual results, uncertainty and unavailable prerequisites separately. A published guide is not a passed lab test.

## Cleanup

No configuration changes; remove any synthetic data you created.

## Sources

[Technical reference](https://www.cisecurity.org/controls). These are independently authored lab tasks; use the reference for actual version requirements. Goal wording and exact Hx/subject links are shown in the portal metadata; alignment is partial, not certification.

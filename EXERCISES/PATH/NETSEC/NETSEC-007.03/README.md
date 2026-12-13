# NETSEC-007.03 · Network change with acceptance tests and rollback

**Exercise code:** NETSEC-007.03 · **Difficulty:** 03 — Medium.

## Purpose

Reviewed change record, baseline/test matrix, rule evidence and demonstrated rollback. This is an authored lab guide awaiting instructor/lab validation. No new VM, scanner, policy or detector is installed by publishing this page.

## Lab requirements

- Kali01 on LAN1; AppSrv01 or the selected VulnSrv on LAN2. OPNsense; OVS or SONiC with the required lab LANs.
- Prepare the exercise service/policy. LAN3 extensions additionally need OT-SRV01 and an OPNsense LAN3 gateway; ARP needs two endpoints on the same VLAN.

## CyberLab preparation

### Required components and network

Select OPNsense, Kali01 on LAN1 and AppSrv01 on LAN2. Record actual data-network IPs (defaults 192.168.1.100 and 192.168.2.25); keep OOBM management available. SONiC mode uses VLAN100/200; ordinary OVS uses the separate LAN bridges. Export OPNsense configuration through System > Configuration > Backups before policy changes. Do not change Proxmox management, WAN or shared OOBM rules. On AppSrv01 create a dedicated public test folder and run `python3 -m http.server 8088 --bind <AppSrv-LAN-IP> --directory <absolute-test-folder>` in a foreground terminal. Check the directory contains no secrets. Confirm a baseline from Kali with `curl --max-time 5 http://<AppSrv-LAN-IP>:8088/`. Stop if that baseline fails; resolve routing/listening first. Port8088 is a temporary exercise service, not preinstalled.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Required knowledge and preceding exercises

Stateful policy, interface direction, configuration exports and positive/negative testing.

- [Network segmentation](../NETSEC-002.02/README.md)

## Tasks

1. Write a change request containing scope, reason, named lab systems, impact, prerequisites, owner, observation window and a precise abort/rollback criterion.

2. Define a matrix permitting only the approved client to the temporary service while preserving management and unrelated traffic. Save configuration and a baseline for every matrix row.

3. Have a peer review the plan. Add the narrow rule at the correct interface/direction/order; record rule identifiers and account for existing connection states without flushing every lab state.

4. Repeat all matrix tests with new connections. Collect rule/log evidence for both allowed and denied outcomes; distinguish connection refusal from policy rejection and timeout.

5. Run the documented rollback, verify the original matrix and write a closure record with actual impact and lessons learned.

## Evidence and acceptance

Reviewed change record, baseline/test matrix, rule evidence and demonstrated rollback. Report actual results, uncertainty and unavailable prerequisites separately. A published guide is not a passed lab test.

## Cleanup

Stop the foreground HTTP server with Ctrl+C; remove only your exercise rules and test folder after exporting evidence.

## Sources

[Technical reference](https://docs.opnsense.org/manual/backups.html). These are independently authored lab tasks; use the reference for actual version requirements. Goal wording and exact Hx/subject links are shown in the portal metadata; alignment is partial, not certification.

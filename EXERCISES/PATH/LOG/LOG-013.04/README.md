# LOG-013.04 · Investigate, contain and verify recovery

**Exercise code:** LOG-013.04 · **Difficulty:** 04 — Medium / hard.

## Purpose

Hypothesis/evidence table, response change log, recovery checks and incident update. This is an authored lab guide awaiting instructor/lab validation. No new VM, scanner, policy or detector is installed by publishing this page.

## Lab requirements

- Wazuh; VulnSrv01 with an enrolled agent; Kali01. OPNsense; OVS or SONiC with the required lab LANs.
- Prepare the controlled event and required earlier evidence. Investigation needs the reversible containment rule; handover needs the incident/timeline records.

## CyberLab preparation

### Required components and network

Complete the Wazuh log-chain setup on Wazuh and VulnSrv01, using Kali01 as client. Install/enroll a compatible agent manually through the actual dashboard instructions; the installer does not enroll student endpoints. Check one known SSH event locally and in Wazuh with correct host, account and time. Prepare a dedicated marker and agree a short observation window. For packet evidence, use Kali capture or the optional SONiC/GuacVM mirror path; Wazuh does not see packets merely because its agent is installed. Prepare a reversible containment rule scoped to the synthetic source/temporary test service, not OOBM/SSH management. Use a copy of your event evidence. The instructor adds a synthetic suspicious marker or service-access event; no malware is installed.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Required knowledge and preceding exercises

Evidence preservation, change approval and a factual event timeline.

- [Observe and report a known security event](../LOG-012.02/README.md)
- [Network change with acceptance tests and rollback](../../NETSEC/NETSEC-007.03/README.md)

## Tasks

1. Form two competing explanations for the known event. Identify what evidence would support or disprove each without changing the original logs.

2. Collect a small timeline from endpoint, SIEM and available network evidence. Record clock/ingestion uncertainty and missing sources.

3. Choose a proportionate reversible containment step with a written impact/rollback plan. Have it reviewed, apply it only to the agreed test flow and verify allowed/denied behavior.

4. Restore the test service/access path, verify normal functionality and document whether the original cause is understood or still uncertain.

5. Write an incident update with scope, actions, evidence, current risk and next owner. Explain how the tested response relates to the wider recovery/continuity plan.

## Evidence and acceptance

Hypothesis/evidence table, response change log, recovery checks and incident update. Report actual results, uncertainty and unavailable prerequisites separately. A published guide is not a passed lab test.

## Cleanup

Remove the temporary containment rule and confirm both management and exercise service baseline; preserve evidence copies.

## Sources

[Technical reference](https://docs.opnsense.org/manual/firewall.html). These are independently authored lab tasks; use the reference for actual version requirements. Goal wording and exact Hx/subject links are shown in the portal metadata; alignment is partial, not certification.

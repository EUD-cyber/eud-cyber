# LOG-014.05 · Escalation, specialist handover and lessons learned

**Exercise code:** LOG-014.05 · **Difficulty:** 05 — Hard.

## Purpose

Escalation rationale, reproducible handover, stakeholder update and improvement backlog. This is an authored lab guide awaiting instructor/lab validation. No new VM, scanner, policy or detector is installed by publishing this page.

## Lab requirements

- Wazuh; VulnSrv01 with an enrolled agent; Kali01. OPNsense; OVS or SONiC with the required lab LANs.
- Prepare the controlled event and required earlier evidence. Investigation needs the reversible containment rule; handover needs the incident/timeline records.

## CyberLab preparation

### Required components and network

Complete the Wazuh log-chain setup on Wazuh and VulnSrv01, using Kali01 as client. Install/enroll a compatible agent manually through the actual dashboard instructions; the installer does not enroll student endpoints. Check one known SSH event locally and in Wazuh with correct host, account and time. Prepare a dedicated marker and agree a short observation window. For packet evidence, use Kali capture or the optional SONiC/GuacVM mirror path; Wazuh does not see packets merely because its agent is installed. Reuse the earlier timeline and response record. Work with synthetic identities and a local evidence directory; do not send reports to real external parties. The instructor assigns analyst, incident lead and specialist roles and supplies an escalation threshold and an uncertainty/incomplete-evidence inject.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Required knowledge and preceding exercises

Confidence in evidence, incident severity, response ownership and secure evidence handling.

- [Investigate, contain and verify recovery](../INVESTIGATION/README.md)
- [Correlate a lab incident timeline](../../INCIDENT-TIMELINE/README.md)

## Tasks

1. Define severity and escalation criteria based on business impact, privileges, spread and evidence confidence. Explain which observed facts meet a criterion.

2. Prepare a specialist handover containing UTC timeline, affected assets, preserved evidence paths/hashes, actions already taken, unresolved questions and proposed next actions.

3. Run a role-play where the recipient must reproduce one conclusion using only the handover. Record missing information and revise the package.

4. Write a concise nontechnical stakeholder update that separates confirmed impact from hypotheses and does not expose credentials or irrelevant personal data.

5. Hold a lessons-learned review and propose two measurable preventive/detective improvements with owners and retests. Link them back to the original evidence; do not rewrite history to make every hypothesis correct.

## Evidence and acceptance

Escalation rationale, reproducible handover, stakeholder update and improvement backlog. Report actual results, uncertainty and unavailable prerequisites separately. A published guide is not a passed lab test.

## Cleanup

No external reports or real users are contacted. Keep agreed sanitized artifacts and restore prior test state.

## Sources

[Technical reference](https://github.com/EUD-cyber/eud-cyber/tree/main/EXERCISES/INCIDENT-TIMELINE). These are independently authored lab tasks; use the reference for actual version requirements. Goal wording and exact Hx/subject links are shown in the portal metadata; alignment is partial, not certification.

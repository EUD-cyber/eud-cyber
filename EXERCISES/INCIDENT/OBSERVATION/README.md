# LOG-012.02 · Observe and report a known security event

**Exercise code:** LOG-012.02 · **Difficulty:** 02 — Easy / medium.

## Purpose

Short factual event report and matching local/SIEM references. This is an authored lab guide awaiting instructor/lab validation. No new VM, scanner, policy or detector is installed by publishing this page.

## Lab requirements

- Wazuh; VulnSrv01 with an enrolled agent; Kali01. OPNsense; OVS or SONiC with the required lab LANs.
- Prepare the controlled event and required earlier evidence. Investigation needs the reversible containment rule; handover needs the incident/timeline records.

## CyberLab preparation

### Required components and network

Complete the Wazuh log-chain setup on Wazuh and VulnSrv01, using Kali01 as client. Install/enroll a compatible agent manually through the actual dashboard instructions; the installer does not enroll student endpoints. Check one known SSH event locally and in Wazuh with correct host, account and time. Prepare a dedicated marker and agree a short observation window. For packet evidence, use Kali capture or the optional SONiC/GuacVM mirror path; Wazuh does not see packets merely because its agent is installed.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Required knowledge and preceding exercises

SSH outcomes, event timestamps and the local-to-SIEM collection chain.

- [Wazuh: trace the log chain](../../WAZUH-LOG-CHAIN/README.md)

## Tasks

1. Record a quiet baseline and a unique marker. Generate one deliberate failed SSH login and one harmless successful administrative action on the agreed lab target.

2. Locate matching local and Wazuh events. Record UTC time, source, target, identity, observed action and document/log references.

3. Write a factual event report separating observed facts from hypotheses. Explain why one failed login alone is not proof of compromise.

4. List the next two checks needed before escalation, including one missing-evidence check. Do not trigger an automatic block or remove evidence.

## Evidence and acceptance

Short factual event report and matching local/SIEM references. Report actual results, uncertainty and unavailable prerequisites separately. A published guide is not a passed lab test.

## Cleanup

Stop the bounded event generation and retain only agreed sanitized evidence.

## Sources

[Technical reference](https://github.com/EUD-cyber/eud-cyber/tree/main/INSTALLFILES/TESTFILES/SIEM). These are independently authored lab tasks; use the reference for actual version requirements. Goal wording and exact Hx/subject links are shown in the portal metadata; alignment is partial, not certification.

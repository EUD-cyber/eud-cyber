# DATA-003.04 · Recovery plan and continuity tabletop

**Exercise code:** DATA-003.04 · **Difficulty:** 04 — Medium / hard.

## Purpose

Recovery/continuity runbook, dependency diagram, timed decision log and handover. This is an authored lab guide awaiting instructor/lab validation. No new VM, scanner, policy or detector is installed by publishing this page.

## Lab requirements

- One assigned Ubuntu guest: AppSrv01 or VulnSrv02; GuacVM/guest-console access.
- Prepare the exercise files, accounts or earlier evidence stated below. These Linux tasks do not require a Windows VM or a Wazuh deployment.
- The earlier backup, restore timings and a synthetic incident case.

## CyberLab preparation

### Required components and network

Use one existing Ubuntu guest (AppSrv01 or VulnSrv02), plus OPNsense/GuacVM for management. No extra VM or backup product is installed by this guide. Open the guest terminal, confirm `hostname`, `ip -br addr`, `date -u`, `python3 --version`, `tar --version` and `sha256sum --version`. Create a private working folder with `mkdir -p ~/cyberlab-evidence`. Store only synthetic files there. The instructor supplies a synthetic incident: an application VM is unavailable and its latest export is suspect. Use your earlier archive and timings. Simulate loss in the scenario; do NOT delete or power off shared VMs. Proxmox-admin actions require an assigned operator and a separate isolated restore target.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Required knowledge and preceding exercises

RPO/RTO, evidence preservation, escalation and the difference between recovery and eradication.

- [Restore data and test the result](../DATA-002.03/README.md)

## Tasks

1. Define business services, owners, dependencies, RPO/RTO, minimum viable operation and the trigger for invoking the recovery plan.

2. Choose a known-good recovery point using available integrity evidence. Explain how you preserve incident evidence and avoid restoring directly into a suspected compromised environment.

3. Create an ordered runbook for identity/access, network, service/data restore, validation and controlled return to service. Identify required keys, tools, staff and unavailable dependencies.

4. Run a tabletop with a missing backup key, delayed restore and unexpected configuration version. Time decisions and revise the runbook. Demonstrate the small file restore from the previous task as the practical validation step.

5. Produce escalation criteria, a specialist handover and a short business update. Distinguish observed recovery performance from the untested whole-business continuity claims.

## Evidence and acceptance

Recovery/continuity runbook, dependency diagram, timed decision log and handover. Report actual results, uncertainty and unavailable prerequisites separately. A published guide is not a passed lab test.

## Cleanup

No shared system is reset. Preserve only the synthetic report and approved backup examples.

## Sources

[Technical reference](https://docs.opnsense.org/manual/backups.html). These are independently authored lab tasks; use the reference for actual version requirements. Goal wording and exact Hx/subject links are shown in the portal metadata; alignment is partial, not certification.

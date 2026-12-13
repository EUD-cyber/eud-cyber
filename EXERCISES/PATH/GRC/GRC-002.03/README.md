# GRC-002.03 · Assess a risk and verify one hardening control

**Exercise code:** GRC-002.03 · **Difficulty:** 03 — Medium.

## Purpose

Risk assessment, cited safeguard/version, narrow change record, retest and residual-risk explanation. This is an authored lab guide awaiting instructor/lab validation. No new VM, scanner, policy or detector is installed by publishing this page.

## Lab requirements

- One assigned Ubuntu guest: AppSrv01 or VulnSrv02; GuacVM/guest-console access.
- Prepare the exercise files, accounts or earlier evidence stated below. These Linux tasks do not require a Windows VM or a Wazuh deployment.

## CyberLab preparation

### Required components and network

Use one existing Ubuntu guest (AppSrv01 or VulnSrv02), plus OPNsense/GuacVM for management. No extra VM or backup product is installed by this guide. Open the guest terminal, confirm `hostname`, `ip -br addr`, `date -u`, `python3 --version`, `tar --version` and `sha256sum --version`. Create a private working folder with `mkdir -p ~/cyberlab-evidence`. Store only synthetic files there. Select one disposable or assigned Ubuntu guest and one low-impact control. Use the actual OS version and current CIS Controls guidance; a benchmark assessment requires a version-matched benchmark, not an arbitrary copied shell command. No CIS tooling or paid benchmark is assumed installed.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Required knowledge and preceding exercises

Risk statements, likelihood/impact, Linux administration and baseline/retest evidence.

- [Asset inventory and CIA impact](../GRC-001.01/README.md)

## Tasks

1. Use the prerequisite asset inventory to state a risk with likelihood, impact, owner and existing controls. Separate a technical weakness from the business consequence.

2. Choose and cite one applicable CIS control/safeguard and define a measurable acceptance criterion. Prefer package-update assessment or narrow permission protection in a dedicated test directory; do not disable shared login paths.

3. Record a baseline, proposed change, dependencies and rollback. Have a peer check scope. Implement only the agreed narrow test control.

4. Repeat the exact positive and negative checks and record side effects. Assess residual risk and what would be needed to claim broader benchmark compliance.

5. Submit a change/risk record linking evidence to the chosen safeguard, then restore the agreed lab baseline.

## Evidence and acceptance

Risk assessment, cited safeguard/version, narrow change record, retest and residual-risk explanation. Report actual results, uncertainty and unavailable prerequisites separately. A published guide is not a passed lab test.

## Cleanup

Restore the dedicated exercise setting unless the instructor accepts the hardened baseline.

## Sources

[Technical reference](https://www.cisecurity.org/controls). These are independently authored lab tasks; use the reference for actual version requirements. Goal wording and exact Hx/subject links are shown in the portal metadata; alignment is partial, not certification.

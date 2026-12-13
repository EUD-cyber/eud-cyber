# GRC-003.04 · Prioritise security improvements for management

**Exercise code:** GRC-003.04 · **Difficulty:** 04 — Medium / hard.

## Purpose

Risk-ranked backlog, evidence appendix, management decision brief and follow-up plan. This is an authored lab guide awaiting instructor/lab validation. No new VM, scanner, policy or detector is installed by publishing this page.

## Lab requirements

- One assigned Ubuntu guest: AppSrv01 or VulnSrv02; GuacVM/guest-console access.
- Prepare the exercise files, accounts or earlier evidence stated below. These Linux tasks do not require a Windows VM or a Wazuh deployment.
- The risk record and saved dependency/SBOM findings or instructor-supplied reports.

## CyberLab preparation

### Required components and network

Use one existing Ubuntu guest (AppSrv01 or VulnSrv02), plus OPNsense/GuacVM for management. No extra VM or backup product is installed by this guide. Open the guest terminal, confirm `hostname`, `ip -br addr`, `date -u`, `python3 --version`, `tar --version` and `sha256sum --version`. Create a private working folder with `mkdir -p ~/cyberlab-evidence`. Store only synthetic files there. Reuse the earlier risk record plus three findings from the Java-dependency/SBOM exercises or instructor-supplied synthetic reports. A live scanner or GRC platform is not required. Record report age, exact components and unavailable evidence.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Required knowledge and preceding exercises

Asset criticality, vulnerability applicability, residual risk and evidence quality.

- [Assess a risk and verify one hardening control](../CIS-CONTROL/README.md)

## Tasks

1. Create a prioritisation table with affected asset, source advisory, actual component/version, exposure, business impact, existing control, proposed action, dependency and accountable owner.

2. Compare raw severity order with business-risk order. Identify one finding that needs verification before a disruptive remediation can be justified.

3. Plan three improvements with measurable outcomes, costs/effort as clearly stated estimates, acceptance tests and residual risks. Include a deferred action with a reasoned acceptance/escalation path.

4. Write a one-page management decision brief and a technical appendix. Explain uncertainties and how the decision would change if a key assumption proves false.

5. Present a retest schedule and a communication/training need. Do not claim a CVE is exploited merely because a scanner lists it.

## Evidence and acceptance

Risk-ranked backlog, evidence appendix, management decision brief and follow-up plan. Report actual results, uncertainty and unavailable prerequisites separately. A published guide is not a passed lab test.

## Cleanup

Documentation only; do not patch or restart shared services as part of the presentation.

## Sources

[Technical reference](https://www.cisecurity.org/controls). These are independently authored lab tasks; use the reference for actual version requirements. Goal wording and exact Hx/subject links are shown in the portal metadata; alignment is partial, not certification.

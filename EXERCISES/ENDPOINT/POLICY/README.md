# DEFSEC-005.03 · Verify an endpoint policy with positive and negative tests

**Exercise code:** DEFSEC-005.03 · **Difficulty:** 03 — Medium.

## Purpose

Policy/control/test matrix, allowed/denied evidence, management comparison and exception record. This is an authored lab guide awaiting instructor/lab validation. No new VM, scanner, policy or detector is installed by publishing this page.

## Lab requirements

- One assigned Ubuntu guest: AppSrv01 or VulnSrv02; GuacVM/guest-console access.
- Prepare the exercise files, accounts or earlier evidence stated below. These Linux tasks do not require a Windows VM or a Wazuh deployment.
- A dedicated unprivileged user and the instructor’s synthetic endpoint policy.

## CyberLab preparation

### Required components and network

Use one existing Ubuntu guest (AppSrv01 or VulnSrv02), plus OPNsense/GuacVM for management. No extra VM or backup product is installed by this guide. Open the guest terminal, confirm `hostname`, `ip -br addr`, `date -u`, `python3 --version`, `tar --version` and `sha256sum --version`. Create a private working folder with `mkdir -p ~/cyberlab-evidence`. Store only synthetic files there. Use the dedicated unprivileged exercise account and narrow maintenance rule from Linux least privilege; keep an administrator session open. The instructor provides a synthetic endpoint policy with patch reporting, allowed maintenance and log-retention requirements. No MDM/EDR product is assumed installed.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Required knowledge and preceding exercises

Endpoint baseline, least privilege and measurable policy requirements.

- [Endpoint inventory and update baseline](../INVENTORY/README.md)
- [Linux least privilege](../../LINUX-PRIVILEGES/README.md)

## Tasks

1. Translate three policy statements into a control, implementation location, owner, expected evidence and acceptance criterion.

2. Test the allowed maintenance action and a denied alternative using the exercise identity. Compare actual results with policy intent.

3. Collect the timestamped patch-status and relevant sudo/journal evidence. Identify any missing monitoring/management capability honestly.

4. Compare manual management with a proposed scalable endpoint-management solution: deployment, policy enforcement, reporting, revocation and failure handling. Separate implemented controls from proposed features.

5. Write a compliance exception with expiry/review condition for one unmet requirement and produce a repeatable verification checklist.

## Evidence and acceptance

Policy/control/test matrix, allowed/denied evidence, management comparison and exception record. Report actual results, uncertainty and unavailable prerequisites separately. A published guide is not a passed lab test.

## Cleanup

Restore only dedicated test-account rules; do not change the class’s authentication policy.

## Sources

[Technical reference](https://documentation.ubuntu.com/server/). These are independently authored lab tasks; use the reference for actual version requirements. Goal wording and exact Hx/subject links are shown in the portal metadata; alignment is partial, not certification.

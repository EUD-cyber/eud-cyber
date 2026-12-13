# DEFSEC-004.01 · Endpoint inventory and update baseline

**Exercise code:** DEFSEC-004.01 · **Difficulty:** 01 — Easy.

## Purpose

Timestamped endpoint inventory, update evidence and a scoped baseline. This is an authored lab guide awaiting instructor/lab validation. No new VM, scanner, policy or detector is installed by publishing this page.

## Lab requirements

- One assigned Ubuntu guest: AppSrv01 or VulnSrv02; GuacVM/guest-console access.
- Prepare the exercise files, accounts or earlier evidence stated below. These Linux tasks do not require a Windows VM or a Wazuh deployment.

## CyberLab preparation

### Required components and network

Use one existing Ubuntu guest (AppSrv01 or VulnSrv02), plus OPNsense/GuacVM for management. No extra VM or backup product is installed by this guide. Open the guest terminal, confirm `hostname`, `ip -br addr`, `date -u`, `python3 --version`, `tar --version` and `sha256sum --version`. Create a private working folder with `mkdir -p ~/cyberlab-evidence`. Store only synthetic files there. Use read-only package queries first: `cat /etc/os-release`, `uname -r`, `systemctl --failed`, `apt list --upgradable` (cached metadata). Refresh package metadata only with the instructor’s agreement and working DNS/egress. This task does not run an automatic distribution upgrade.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Required knowledge and preceding exercises

Linux terminal use, packages and the difference between a VM, container and endpoint.

No preceding exercise is mandatory.

## Tasks

1. Inventory OS/build, kernel, role, installed security-relevant packages, active services and listening sockets (`ss -lntup`). Separate observations from assumptions.

2. Record package-metadata age and available updates. Explain why an empty cached update list is not proof of current patch status.

3. Choose one package advisory or instructor-supplied update case and document current/fixed version, expected impact and a safe test/rollback proposal.

4. Define a small endpoint baseline and the evidence required to revisit it. Identify one out-of-scope device type, such as an unmanaged phone or IoT device.

## Evidence and acceptance

Timestamped endpoint inventory, update evidence and a scoped baseline. Report actual results, uncertainty and unavailable prerequisites separately. A published guide is not a passed lab test.

## Cleanup

No package upgrade is required; remove only your synthetic evidence working copies.

## Sources

[Technical reference](https://documentation.ubuntu.com/server/). These are independently authored lab tasks; use the reference for actual version requirements. Goal wording and exact Hx/subject links are shown in the portal metadata; alignment is partial, not certification.

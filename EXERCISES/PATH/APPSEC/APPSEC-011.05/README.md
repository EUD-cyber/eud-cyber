# APPSEC-011.05 · Security design and error-handling review

**Exercise code:** APPSEC-011.05 · **Difficulty:** 05 — Hard.

## Purpose

Policy-to-test matrix, threat/data-flow diagram, observed error evidence and reviewed design. This is an authored lab guide awaiting instructor/lab validation. No new VM, scanner, policy or detector is installed by publishing this page.

## Lab requirements

- Kali01/02; VulnSrv01/02 (Juice Shop). OPNsense; OVS or SONiC with the required lab LANs.
- Prepare Docker/Compose and start Juice Shop. Proxy tasks also require Burp Suite or ZAP; white-box review needs matching source code.

## CyberLab preparation

### Required components and network

Complete the existing Juice Shop and DevTools/proxy preparation. On the chosen VulnSrv, start the prepared stack with `cd /opt/juiceshop`, `sudo docker compose up -d`, and `sudo docker compose ps`; if the folder is absent, use the existing Juice Shop download instructions. From Kali verify `http://<VulnSrv-LAN-IP>:3010`. Create synthetic training accounts. Record the installed Juice Shop version and select the named challenge family from its Score Board/official guide; if unavailable, record that and agree an equivalent task with the instructor. No application changes or new VM are automatic. The instructor agrees a small training feature, its intended policy and five test cases. Black-box tests use the existing app; white-box work additionally requires the exact matching source tag from the official Juice Shop repository or an instructor-owned sample. Record which mode is available. Do not patch the shared running application or claim an untested design is deployed.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Required knowledge and preceding exercises

Trust boundaries, session controls, input validation, error responses and policy requirements.

- [Juice Shop: session and token boundaries](../APPSEC-009.03/README.md)

## Tasks

1. Draw a data-flow diagram for one feature, identify assets/trust boundaries and translate the agreed policy into three testable security requirements.

2. Create normal, missing-field, malformed-input, unauthorized and internal-failure cases. Observe actual responses without causing broad service disruption; use instructor-supplied fault output where safely inducing an internal error is unavailable.

3. Assess information exposure, stable error contracts, server-side authorization and logging/redaction. With matching source, trace one validation/error path; otherwise label conclusions as black-box only.

4. Propose a revised design with validation, safe exception handling, session boundaries and audit events. Define positive/negative regression tests and an acceptance/rollback plan.

5. Peer-review the proposal against policy. Optionally implement it ONLY in a separately assigned disposable sample, recording source version and retests. A design report alone is not a deployed fix.

## Evidence and acceptance

Policy-to-test matrix, threat/data-flow diagram, observed error evidence and reviewed design. Report actual results, uncertainty and unavailable prerequisites separately. A published guide is not a passed lab test.

## Cleanup

Restore test-account/session state; retain sanitized evidence and leave the shared application unchanged.

## Sources

[Technical reference](https://owasp.org/www-project-web-security-testing-guide/). These are independently authored lab tasks; use the reference for actual version requirements. Goal wording and exact Hx/subject links are shown in the portal metadata; alignment is partial, not certification.

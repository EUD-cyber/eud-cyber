# APPSEC-007.03 · Juice Shop: investigate SQL injection

**Exercise code:** APPSEC-007.03 · **Difficulty:** 03 — Medium.

## Purpose

Paired normal/test requests, actual outcome, evidence limits and a remediation/retest proposal. This is an authored lab guide awaiting instructor/lab validation. No new VM, scanner, policy or detector is installed by publishing this page.

## Lab requirements

- Kali01/02; VulnSrv01/02 (Juice Shop). OPNsense; OVS or SONiC with the required lab LANs.
- Prepare Docker/Compose and start Juice Shop. Proxy tasks also require Burp Suite or ZAP; white-box review needs matching source code.

## CyberLab preparation

### Required components and network

Complete the existing Juice Shop and DevTools/proxy preparation. On the chosen VulnSrv, start the prepared stack with `cd /opt/juiceshop`, `sudo docker compose up -d`, and `sudo docker compose ps`; if the folder is absent, use the existing Juice Shop download instructions. From Kali verify `http://<VulnSrv-LAN-IP>:3010`. Create synthetic training accounts. Record the installed Juice Shop version and select the named challenge family from its Score Board/official guide; if unavailable, record that and agree an equivalent task with the instructor. No application changes or new VM are automatic.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Required knowledge and preceding exercises

HTTP parameters, SQL query intent and normal versus modified requests.

- [Juice Shop: DevTools and web proxy](../APPSEC-003.02/README.md)

## Tasks

1. Choose one instructor-approved SQL-injection challenge in your own Juice Shop instance. Identify the endpoint, input and expected authorization/data boundary.

2. Capture a valid baseline request and response. Use the official challenge hints for your installed version, then make one controlled input change at a time; do not run broad automated exploitation.

3. Compare response bodies, status and challenge outcome. Explain whether your evidence shows syntax handling, authentication bypass or unauthorized data access; a database error alone proves neither of the latter.

4. Describe parameterized queries, least database privilege and a regression test for the observed weakness. Identify which controls you can evaluate from black-box evidence and which need code/config access.

## Evidence and acceptance

Paired normal/test requests, actual outcome, evidence limits and a remediation/retest proposal. Report actual results, uncertainty and unavailable prerequisites separately. A published guide is not a passed lab test.

## Cleanup

Stop proxy interception and the exercise stack when not shared; preserve redacted reports, not live session tokens.

## Sources

[Technical reference](https://pwning.owasp-juice.shop/). These are independently authored lab tasks; use the reference for actual version requirements. Goal wording and exact Hx/subject links are shown in the portal metadata; alignment is partial, not certification.

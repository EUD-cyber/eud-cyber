# APPSEC-009.03 · Juice Shop: session and token boundaries

**Exercise code:** APPSEC-009.03 · **Difficulty:** 03 — Medium.

## Purpose

Session lifecycle diagram, sanitized test matrix and evidence-backed control proposals. This is an authored lab guide awaiting instructor/lab validation. No new VM, scanner, policy or detector is installed by publishing this page.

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

Cookies, bearer tokens, authentication, authorization and clean browser sessions.

- [Juice Shop: DevTools and web proxy](../APPSEC-003.02/README.md)

## Tasks

1. Create two synthetic training identities in separate browser profiles/containers. Record login, token/cookie storage and an authenticated request for each without copying secrets into a public report.

2. Inspect a token’s readable claims and distinguish them from signature validation. Change a claim only in your own isolated test request and observe the server’s actual response.

3. Compare logout and a previously issued token using a fresh scoped request, if permitted by the application. Record whether revocation, expiry or browser-local deletion explains the result.

4. Test one role-protected operation with both identities where the installed challenge supports it. Explain token possession versus authorization and propose expiry/revocation/storage controls.

## Evidence and acceptance

Session lifecycle diagram, sanitized test matrix and evidence-backed control proposals. Report actual results, uncertainty and unavailable prerequisites separately. A published guide is not a passed lab test.

## Cleanup

Log out both accounts, remove private token notes and undo proxy settings.

## Sources

[Technical reference](https://owasp.org/www-project-web-security-testing-guide/). These are independently authored lab tasks; use the reference for actual version requirements. Goal wording and exact Hx/subject links are shown in the portal metadata; alignment is partial, not certification.

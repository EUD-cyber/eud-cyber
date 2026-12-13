# APPSEC-008.03 · Juice Shop: input, output and browser execution

**Exercise code:** APPSEC-008.03 · **Difficulty:** 03 — Medium.

## Purpose

Input-to-DOM trace, isolated proof, classification rationale and safe-rendering retests. This is an authored lab guide awaiting instructor/lab validation. No new VM, scanner, policy or detector is installed by publishing this page.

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

Browser DOM, request/response inspection and the difference between text and executable markup.

- [Juice Shop: DevTools and web proxy](../APPSEC-003.02/README.md)

## Tasks

1. Select one XSS challenge supported by the installed version and use only your training account/browser. Record where input enters and where it is rendered.

2. Start with a harmless unique text marker and trace its path through request, response and DOM. Identify whether the exercise is server reflected, stored or client-side from actual evidence.

3. Use the official challenge’s harmless proof of execution, such as a local visual marker. Do not exfiltrate cookies, target another student or persist payloads beyond your test.

4. Explain context-sensitive output encoding, safe DOM APIs and the limitations of relying on a WAF/CSP alone. Design one positive and one negative regression test.

## Evidence and acceptance

Input-to-DOM trace, isolated proof, classification rationale and safe-rendering retests. Report actual results, uncertainty and unavailable prerequisites separately. A published guide is not a passed lab test.

## Cleanup

Remove your own stored test marker, log out, and stop the stack when agreed.

## Sources

[Technical reference](https://pwning.owasp-juice.shop/). These are independently authored lab tasks; use the reference for actual version requirements. Goal wording and exact Hx/subject links are shown in the portal metadata; alignment is partial, not certification.

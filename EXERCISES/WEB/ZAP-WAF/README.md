# APPSEC-010.04 · Scoped ZAP findings and WAF comparison

**Exercise code:** APPSEC-010.04 · **Difficulty:** 04 — Medium / hard.

## Purpose

ZAP scope/export, one validated finding, WAF comparison and a bounded retest report. This is an authored lab guide awaiting instructor/lab validation. No new VM, scanner, policy or detector is installed by publishing this page.

## Lab requirements

- Kali01/02; VulnSrv01/02 with the selected Juice Shop/WAF or DVWA project. OPNsense; OVS or SONiC with the required lab LANs.
- Prepare Docker/Compose, start the selected project and verify WAF logs. Install ZAP for the ZAP task; use the stated proxy tool for the other tests.

## CyberLab preparation

### Required components and network

Complete the existing Juice Shop and DevTools/proxy preparation. On the chosen VulnSrv, start the prepared stack with `cd /opt/juiceshop`, `sudo docker compose up -d`, and `sudo docker compose ps`; if the folder is absent, use the existing Juice Shop download instructions. From Kali verify `http://<VulnSrv-LAN-IP>:3010`. Create synthetic training accounts. Record the installed Juice Shop version and select the named challenge family from its Score Board/official guide; if unavailable, record that and agree an equivalent task with the instructor. No application changes or new VM are automatic. ZAP is a manual prerequisite: run `command -v zaproxy` on Kali; if absent, install a reviewed official release following https://www.zaproxy.org/download/ and record its version. Launch its browser/proxy against the private training instance. Create a context including ONLY that origin, exclude logout/destructive endpoints, and start with passive browsing. Prepare the separate WAF stack using the prerequisite and verify its actual port/logs before active tests; do not run overlapping Compose stacks simultaneously.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Required knowledge and preceding exercises

Proxy contexts, active versus passive scanning, WAF rules and false-positive validation.

- [WAF and DVWA](../../WEB-WAF-DVWA/README.md)

## Tasks

1. Browse a small agreed application workflow through ZAP and record passive findings with rule, URL, evidence and risk description.

2. For one finding, replay a minimal test manually and decide whether the application is actually affected. Record a false positive or insufficient-evidence case without silently deleting it.

3. With instructor approval run a small context-limited active scan against that disposable training workflow. Record scope, exclusions, rate/time limits and application impact.

4. Compare one normal and one suspicious request through the direct/proxy and WAF paths. Verify actual WAF audit evidence and investigate any blocked normal request before proposing a narrow exclusion.

5. Retest the application and WAF control separately. A cleaner scan report or WAF block does not prove the underlying application weakness was fixed.

## Evidence and acceptance

ZAP scope/export, one validated finding, WAF comparison and a bounded retest report. Report actual results, uncertainty and unavailable prerequisites separately. A published guide is not a passed lab test.

## Cleanup

Stop scans, remove only your context/test exclusions, restore proxy/browser settings and stop temporary stacks.

## Sources

[Technical reference](https://www.zaproxy.org/docs/desktop/start/features/contexts/). These are independently authored lab tasks; use the reference for actual version requirements. Goal wording and exact Hx/subject links are shown in the portal metadata; alignment is partial, not certification.

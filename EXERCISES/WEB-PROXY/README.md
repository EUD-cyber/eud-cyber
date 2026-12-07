# Inspect Juice Shop with DevTools and a web proxy

## Requirements

Start [Juice Shop](../JUICESHOP/README.md) on VulnSrv01. Use a lab browser on Kali
and Burp Suite or ZAP if installed (check `command -v burpsuite` and
`command -v zaproxy` separately). These tools are not guaranteed
by every Kali image; install a reviewed distribution package if absent. Scope
the proxy to the actual private lab URL, e.g. `http://192.168.1.20:3010`.

## Tasks

1. With browser DevTools, inspect a normal registration/login request. Which
   validations happen in the browser, and which are enforced by the server?
2. Configure the proxy/browser and replay one request. Change one benign field
   at a time; compare status, body and application behavior. Keep the scope local.
3. Select an introductory official Juice Shop input-validation challenge. Record
   the request change and evidence of the resulting behavior. Use the installed
   application's Score Board and [official guide](https://pwning.owasp-juice.shop/)
   for challenge/version-specific instructions and progressive hints.
4. Inspect a session token issued to your own training account. Identify what
   its fields claim, then distinguish decoding from signature verification.
   Test logout/password-change behavior using only your exercise accounts.
5. Optional: run a bounded, lab-scoped proxy scan. Review one reported issue
   manually. Distinguish scanner findings from confirmed behavior.
6. Correlate a selected request with the nginx access/error logs. If collecting
   into Wazuh, configure/verify the actual log source yourself; no alert is implied.

## Evidence and cleanup

Submit sanitized before/after requests, response evidence, tool scope and one
remediation/retest. Do not include live session tokens in the report. Remove the
test browser proxy/custom CA settings and stop the Compose project when finished.

Inspired by [IU Juice Shop](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-3/dag-2/opgaver.md)
and [IU ZAP](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-4/dag-2/opgaver.md).

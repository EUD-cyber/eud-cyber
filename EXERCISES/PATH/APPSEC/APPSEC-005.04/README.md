# APPSEC-005.04 · Juice Shop business logic and role enforcement

**Exercise code:** APPSEC-005.04 · **Difficulty:** 04 — Medium / hard.

## Lab requirements

- Kali01/02; VulnSrv01/02 (Juice Shop). OPNsense; OVS or SONiC with the required lab LANs.
- Prepare Docker/Compose and start Juice Shop. Proxy tasks also require Burp Suite or ZAP; white-box review needs matching source code.

## CyberLab preparation

### Required components and network

OPNsense, GuacVM, Kali01/02 and one selected VulnSrv. Use the VulnSrv data-network address, not its OOBM IP; defaults are VulnSrv01 192.168.1.20 or VulnSrv02 192.168.2.21. Permit only the intended test flow through OPNsense when crossing LANs.

### Setup before starting

On the VulnSrv check `sudo docker version` and `sudo docker compose version`. Start the prepared Juice Shop project from `/opt/juiceshop` with `sudo docker compose up -d` only if it is not already running. If files are missing, use the complete download block in the Juice Shop guide below. On Kali check `curl`, browser DevTools and your reviewed proxy tool; configure the proxy browser before using it. Optional tools are not implied by VM deployment.

### Ready check and reset

From Kali, open `http://<VulnSrv-LAN-IP>:3010` and save a normal response; confirm the project with `sudo docker compose ps` on the server. Create synthetic training accounts. Resolve listening/routing/DNS failures before any challenge. Stop only your own project when done; do not remove shared volumes.

[Exercise library](../../../README.md)

## Purpose and preparation

Start the private lab service using the [Juice Shop setup](../APPSEC-001.01/README.md).
Complete [DevTools and web proxy](../APPSEC-003.02/README.md) first. Use disposable
accounts and lab-only data; no real payment or external target is needed.
Record the installed image version/digest and consult its Score Board and
[official companion guide](https://pwning.owasp-juice.shop/).

The challenge names below come from the course. Availability and exact request
formats depend on the installed Juice Shop version. Verify them before the
lesson; record a version mismatch instead of assuming an old payload must work.

## Tasks

1. **Deluxe Fraud:** inspect the normal membership/payment flow with an exercise
   account. Identify the request carrying the payment decision. In a scoped
   proxy replay, change only that decision and compare status, response and
   actual account state. Explain which server-side invariant should be enforced.
2. **Payback Time:** capture a normal basket update/checkout. Test whether the
   server validates an out-of-range or negative quantity. Record the final
   basket/order calculation, not just a successful HTTP status. Keep the test
   inside this disposable lab instance.
3. **Admin Registration:** compare the registration form with its API request.
   Investigate whether a user-supplied role attribute is accepted, ignored or
   rejected. Verify resulting privileges through a protected operation using
   your disposable account; a response echoing `admin` alone proves nothing.
4. For each task, save one normal request and one changed request. Explain
   authentication, authorization and business-rule validation separately.
5. Confirm the installed challenge's completion indicator if available, then
   describe a server-side fix and a regression test with allowed/denied inputs.
   A WAF signature alone is not a demonstrated repair of application logic.

## Evidence and cleanup

Submit three case reports: intended rule, changed field, actual server effect,
evidence and proposed validation. Redact session tokens. Remove exercise accounts
and data where supported; otherwise stop the disposable project and document
its remaining state. Do not delete a shared volume without a separate reset
agreement. Restore proxy/browser settings and stop temporary services.

Source inspiration: [IU web application tasks](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-3/dag-2/opgaver.md).
Use the official guide for hints appropriate to the installed version.

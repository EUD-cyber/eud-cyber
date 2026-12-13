# APPSEC-012.03 · Does an old token survive a password change?

**Exercise code:** APPSEC-012.03 · **Difficulty:** 03 — Medium.

This is an independently selectable exercise; complete its explicit prerequisites first.

## Purpose

Replay one owned authenticated request before and after password change, and verify identity rather than HTTP status alone.

## Lab requirements

- Kali01/02; VulnSrv01/02 (Juice Shop). OPNsense; OVS or SONiC with the required lab LANs.
- Prepare Docker/Compose and start Juice Shop. Proxy tasks also require Burp Suite or ZAP; white-box review needs matching source code.

## CyberLab preparation

### Required components and network

Use Kali with Burp Suite or ZAP and the existing Juice Shop stack on VulnSrv01/02 through its data-network address, normally http://192.168.1.20:3010 or http://192.168.2.21:3010. Complete the DevTools/proxy prerequisite. No public target or other student's account is permitted. Browser/proxy tools and the running application must be checked explicitly.

### Setup before starting

Follow the Juice Shop guide's complete download/start instructions if /opt/juiceshop is absent. On the chosen server run sudo docker compose up -d and sudo docker compose ps from that project. Record its version. Create one synthetic training account and verify that this version supports changing its password. Use the proxy browser or configure the browser's proxy as in the prerequisite.

### Ready check and reset

Open a protected account-related request in the proxy, replay it unchanged and prove the response identifies your user. Without its token the request must no longer return the same authenticated identity. Resolve a public endpoint, stale cookie or nonworking baseline before proceeding. Keep tokens only in the private proxy session, then log out, discard that session and undo only your proxy settings.

## Prerequisites and progression

**Required knowledge:** HTTP, bearer tokens, authentication, browser sessions and proxy replay.

**Complete first:** [Juice Shop: DevTools and web proxy](../APPSEC-003.02/README.md)

**Recommended before:** [Juice Shop: session and token boundaries](../APPSEC-009.03/README.md)

**Continue with:** [Security design and error-handling review](../APPSEC-011.05/README.md)

## Tasks

1. Log in using your synthetic account. Find its authenticated identity request in DevTools/proxy history (in some Juice Shop versions, `/rest/user/whoami`). Select an actual supported endpoint; record method, path and the identity field in its response. A `200` with an empty user is not authenticated success.
2. Send it to Burp Repeater or ZAP's manual request editor. Keep the original token **T0** privately. Replay unchanged, then remove the authentication header and any session cookies. Compare actual identity/response content. If unauthenticated replay still identifies the user, inspect remaining authentication inputs or choose a genuinely protected operation.
3. Record T0 issue/expiry claims when present by locally decoding the JWT payload. Do not upload it to an online decoder. Claims are readable assertions; decoding is not signature verification. Preserve exact request data privately and avoid automatic cookie-jar updates during replay.
4. Change the password through the application's normal UI using the current password. Confirm the change actually succeeded: a fresh private browser session rejects the old password and accepts the new one. Do not confuse client-side form feedback with a completed server change.
5. Immediately replay the original request with T0, explicitly restoring its original Authorization header and removing newly issued cookies/tokens. Record UTC time and returned identity. Compare with a fresh token **T1** and with no token. If T0 has expired during the test, repeat with a fresh baseline rather than attributing rejection to password change.
6. Fill a four-row table: T0 before change, no-token baseline, T0 after change, T1 after change. State whether this installed version revokes existing sessions, waits for expiry or shows an unresolved result. An accepted old token is an observation to assess against policy; do not assume every system promises immediate revocation.
7. Propose a policy for password-change and account-compromise events: reauthentication, invalidating affected sessions/refresh tokens, expiry and user notification. Design a repeatable acceptance test and explain trade-offs. You are not modifying the shared application in this task.

## Evidence and acceptance

Submit version, endpoint/method, sanitised request/response excerpts, timestamps, the four comparisons and a justified revocation recommendation. Replace token values and passwords with labels. Success means a controlled, evidence-backed result, whether T0 is accepted or rejected; reporting only HTTP codes is insufficient.

## Cleanup

Log out all test sessions, close private profiles, discard proxy history containing credentials and restore proxy settings. Do not reuse the training password. Stop the Juice Shop project only if it is yours and no classmate uses it.

## Learning paths and curriculum

**Paths:** Web and application security; Identity and access management. See the [learning-path overview](../../../README.md#learning-paths).

- **H3 / Application Security 1 / goals 1, 5**. [Curriculum source](https://cyber-otter-be5.notion.site/429b5effe0a8802c8be2c66c5dd518c0).
  - 1: Lærlingen kan beskrive grundprincipper for applikationssikkerhed og identificere typiske applikationstrusler.
  - 5: Lærlingen har kendskab til sikkerhedsstandarder, webprotokoller og værktøjer som SIEM og OWASP med henblik på at styrke applikationssikkerhed.
- **H4 / Application Security 1 / goals 1, 5**. [Curriculum source](https://cyber-otter-be5.notion.site/429b5effe0a880d7a052e6f71344a831).
  - 1: Lærlingen kan beskrive grundprincipper for applikationssikkerhed og identificere typiske applikationstrusler.
  - 5: Lærlingen har kendskab til sikkerhedsstandarder, webprotokoller og værktøjer som SIEM og OWASP med henblik på at styrke applikationssikkerhed.
- **H5 / Application Security 3 / goals 2**. [Curriculum source](https://cyber-otter-be5.notion.site/429b5effe0a880dabedfd659cfae4767).
  - 2: Lærlingen kan identificere og implementere foranstaltninger til at beskytte applikationer mod angreb, herunder brug af Web-Proxy løsninger, samt udføre logging, overvågning og penetrationstest.

**Partial coverage:** Use a scoped web proxy to test session revocation after a password change and document actual authenticated response data, expiry and remediation limits. This is not certification of the complete objective.

## Sources and validation status

- [OWASP: session management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
- [IU: Juice Shop session exercises](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-3/dag-2/opgaver.md)

Independently authored teaching material; source/version references were reviewed on 2026-12-13. Publication and automated asset checks are not a completed classroom lab. The Danish manual verification field starts at **Kontrolleret = Nej**; only the instructor changes it after verification.

# APPSEC-002.03 · WAF comparison and DVWA

**Exercise code:** APPSEC-002.03 · **Difficulty:** 03 — Medium.

## Lab requirements

- Kali01/02; VulnSrv01/02 with the selected Juice Shop/WAF or DVWA project. OPNsense; OVS or SONiC with the required lab LANs.
- Prepare Docker/Compose, start the selected project and verify WAF logs. Install ZAP for the ZAP task; use the stated proxy tool for the other tests.

## CyberLab preparation

### Required components and network

OPNsense, GuacVM, Kali and one VulnSrv with the Juice Shop-WAF or DVWA files. Record actual service ports: the supplied Juice Shop-WAF proxy uses3010 and WAF3020; verify Compose rather than applying these ports to every stack.

### Setup before starting

If absent, clone the reviewed repository INSIDE the guest (`git clone --depth 1 https://github.com/EUD-cyber/eud-cyber.git ~/cyberlab-exercises-repo`) and inspect `INSTALLFILES/DOCKERFILES/JUICESHOP-WAF` or `DVWA`. Keep the entire folder/configuration together and run Compose there. Stop an overlapping Juice Shop stack before starting this one. Check mounted WAF configuration and audit/error logs; an empty log directory is not a detection feed.

### Ready check and reset

Run `sudo docker compose config`, `sudo docker compose up -d` and `sudo docker compose ps` in the selected folder. From Kali verify a normal request through each configured path and find its server log. Preserve configuration and restore/remove only exercise-specific exclusions afterwards.

## Practical WAF comparison and false-positive tuning

Use the prepared stack on VulnSrv01 and a lab browser/proxy on Kali. Confirm
the actual published ports and use its LAN address. Keep other conflicting
Juice Shop/DVWA projects stopped, not unrelated containers.

1. Record a normal request through nginx3010 and WAF3020. Compare response and
   nginx/WAF logs. Confirm which endpoint is actually being tested.
2. Choose one installed Juice Shop injection challenge using the official guide.
   Send the same bounded lab request through each path. Record whether it reaches
   the application, not just whether a browser displays an error.
3. Before rule-ID exercises, enable and verify WAF audit/error logging for the
   chosen image. The default CyberLab recipe does **not** preconfigure the full
   host audit-log mounts/CRS exclusions shown in the IU course. Review the current
   upstream image documentation, configure one owned log directory and confirm
   an actual record before proceeding. Do not assume logs are already in Wazuh.
4. Find the matching CRS rule ID and explain what input it matched. If nothing
   is blocked/logged, investigate engine state, path and rule configuration.
5. Identify a legitimate request blocked by your tested configuration, if one
   exists. Otherwise document that none was reproduced. Create a narrow
   URI/rule-specific exclusion only for a demonstrated false positive; do not
   disable the whole WAF. Retest both the legitimate request and the original
   attack example, and restore the original configuration afterwards.
6. If using Wazuh, configure the actual log input and build/validate any desired
   detection yourself. An ingested WAF event is not automatically a tested rule.

Deliver before/after request/response/log evidence, rule IDs where observed,
the exact exception and rollback. Behavior depends on installed versions;
avoid hardcoding a course's historical bypass or paranoia-variable name.
Source inspiration: [IU ZAP/WAF tasks](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-4/dag-2/opgaver.md).

## Stack setup and limitations

[Juice Shop + WAF](../../../../INSTALLFILES/DOCKERFILES/JUICESHOP-WAF/docker-compose.yml)
publishes proxy port 3010, WAF port 3020 and direct application port 80. The
[DVWA stack](../../../../INSTALLFILES/DOCKERFILES/DVWA/docker-compose.yml) also uses port
80. These stacks have overlapping ports/container names: stop the previous stack
with `docker compose down` before starting another. Use the corresponding
`/opt/juiceshop-waf` or `/opt/dvwa` directory.

Compare allowed/blocked requests and WAF logs rather than assuming every attack
is blocked. These legacy recipes use mutable upstream images; application/database
compatibility and WAF behavior need checking on the chosen versions. Their
presence is not a claim of a fully tested current application deployment.

For manual setup, download `docker-compose.yml` and, for the WAF stack,
`default.conf` from the linked folder using the [Juice Shop download pattern](../APPSEC-001.01/README.md),
substituting `JUICESHOP-WAF` or `DVWA` in BASE.

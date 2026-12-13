# IAM-004.03 · Trace a simulated session with RADIUS accounting

**Exercise code:** IAM-004.03 · **Difficulty:** 03 — Medium.

This is an independently selectable exercise; complete its explicit prerequisites first.

## Purpose

Send real Start, Interim-Update and Stop packets and distinguish accounting from authentication.

## Lab requirements

- AppSrv01 or VulnSrv (Ubuntu) with Docker/Compose, Git and OpenSSL; the RADIUS-ACCOUNTING project.
- Start the separate RADIUS server and simulated NAS on their internal Docker network. No physical switch, Wazuh or published host port is required.

## CyberLab preparation

### Required components and network

Use an assigned Ubuntu AppSrv01/VulnSrv guest with Docker Engine, the Compose plugin, Git and OpenSSL. Check those tools before starting; install missing tools through the school's approved Ubuntu setup. The separate accounting project uses an internal Docker network, publishes no host ports and does not change the existing RADIUS/LDAP stack. No physical switch or 802.1X client is required.

### Setup before starting

Retrieve the complete RADIUS-ACCOUNTING directory using its setup guide below, inspect Dockerfile/Compose/configurations, generate a fresh private .env secret, build and start radius with --wait. Keep all relative input/configuration files together. Do not copy the open client-range setting into the existing host-exposed server.

### Ready check and reset

Check compose ps, send one Start and prove an Accounting-Response plus its persisted detail record before interpreting session data. The supplied NAS and duration/counters are simulated; no real user connection is created. Save sanitised evidence, then compose down from your own project directory. Keep logs private and do not delete shared volumes.

## Prerequisites and progression

**Required knowledge:** RADIUS client/server roles, shared secrets, UDP and the AAA distinction.

**Complete first:** [RADIUS and LDAP](../IAM-001.03/README.md)

**Recommended before:** None.

**Continue with:** [Authentication versus authorization](../IAM-003.04/README.md)

## Setup

Follow the [complete accounting project guide](../../../../INSTALLFILES/DOCKERFILES/RADIUS-ACCOUNTING/README.md). It provides all clone/copy, secret-generation, build/start, send, inspect and stop commands. Run them inside the Linux guest. Work from the copied `~/cyberlab-accounting` directory.

On the assigned Linux guest, retrieve all project files into a fresh private directory:

```bash
git clone --depth 1 https://github.com/EUD-cyber/eud-cyber.git ~/cyberlab-accounting-source
cp -a ~/cyberlab-accounting-source/INSTALLFILES/DOCKERFILES/RADIUS-ACCOUNTING ~/cyberlab-accounting
cd ~/cyberlab-accounting
sudo docker version
sudo docker compose version
umask 077
printf 'RADIUS_LAB_SECRET=%s\n' "$(openssl rand -hex 24)" > .env
sudo docker compose config --quiet
sudo docker compose up --build -d --wait radius
sudo docker compose ps
```

Inspect the Dockerfile and configuration before starting. Internet access is needed for the build; the accounting exchange stays on an isolated internal network. Record the source revision, image ID and `sudo docker compose exec -T radius freeradius -v`. Do not reuse a working directory or publish .env. The negative test is `sudo docker compose run --rm -T -e RADIUS_LAB_SECRET=wrong-lab-secret nas < start.txt`. Optional packet observation on the Linux Docker host uses `sudo tcpdump -ni any -c 12 'udp port 1813'` before sending requests. Stop with Ctrl+C if needed; duplicate interface observations are not automatically retries.

## Tasks

1. Draw client → UDP1813 → accounting listener → detail file. Compare this with the existing authentication exercise on UDP1812. Inspect `start.txt`, `interim.txt` and `stop.txt`. Which fields identify the same session? `NAS-IP-Address=192.0.2.10` is a synthetic attribute, not this container's transport source address.
2. Record the current detail-file record count, then send `sudo docker compose run --rm -T nas < start.txt`. Save the Accounting-Response and find the corresponding accepted Start in the detail file. A container marked healthy is insufficient.
3. Send the other two files, one at a time:

```bash
sudo docker compose run --rm -T nas < interim.txt
sudo docker compose run --rm -T nas < stop.txt
sudo docker compose exec -T radius sh -c 'cat /var/log/freeradius/radacct/*/detail-*'
```

4. Build a three-row table of server receive time, user, session ID, status, claimed duration and octet counters. Explain why the supplied 30/60-second values and counters are synthetic assertions, not a measured login duration or independently verified network usage. An Accounting-Response acknowledges processing, not the truth of every attribute.
5. Record a new baseline count and run the project's wrong-secret command once. Expect no valid response and no additional accepted detail record for that request. Diagnose the result from the actual output; do not confuse a bad secret with an unknown user's password.
6. Optional: use the project's bounded tcpdump command to view the three exchanges. Identify request/response direction and readable attributes. Traditional RADIUS accounting does not encrypt the whole packet. Do not publish captures or .env.
7. Describe what a real NAS would need to send Start/Interim/Stop on actual connect/disconnect and how you would validate it. This exercise has not enabled accounting on OPNsense, a switch or an access point. The IU accounting task is incomplete; this is an independent working adaptation, not a claim that its network integration is finished.

## Evidence and acceptance

Submit three acknowledged statuses and their detail records, the correlation table, the negative test and a clear separation of authentication/authorisation/accounting. Match new records by receive time and count when repeating the fixed session ID. Do not claim a real login occurred.

## Cleanup

Run `sudo docker compose down` in your own project directory. Retain the private log volume for review. A fresh repeat can use a new Compose project name consistently. Remove your local .env only when retiring the lab.

## Learning paths and curriculum

**Paths:** Identity and access management; Log analysis, detection and incident response. See the [learning-path overview](../../../README.md#learning-paths).

- **H3 / Data Security 1 / goals 2**. [Curriculum source](https://cyber-otter-be5.notion.site/429b5effe0a8802c8be2c66c5dd518c0).
  - 2: Lærlingen har kendskab til relevante lovgivningsmæssige rammer, herunder GDPR og databeskyttelsesprincipper, samt forståelse for compliance-begreber som Zero Trust og AAA (authentication, authorization, audit, etc.).
- **H4 / Data Security 1 / goals 2**. [Curriculum source](https://cyber-otter-be5.notion.site/429b5effe0a880d7a052e6f71344a831).
  - 2: Lærlingen har kendskab til relevante lovgivningsmæssige rammer, herunder GDPR og databeskyttelsesprincipper, samt forståelse for compliance-begreber som Zero Trust og AAA (authentication, authorization, audit, etc.).

**Partial coverage:** Explain and demonstrate the accounting/audit part of AAA through accepted accounting packets, persisted records and a wrong-secret negative test; no switch NAC or legal compliance certification is claimed. This is not certification of the complete objective.

## Sources and validation status

- [FreeRADIUS: radclient](https://www.freeradius.org/radiusd/man/radclient.html)
- [IU: AAA and unfinished accounting task](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-3/dag-1-session-4/aaa.md)

Independently authored teaching material; source/version references were reviewed on 2026-12-13. Publication and automated asset checks are not a completed classroom lab. The Danish manual verification field starts at **Kontrolleret = Nej**; only the instructor changes it after verification.

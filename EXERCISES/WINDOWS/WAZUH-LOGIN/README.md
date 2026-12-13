# LOG-016.03 · Trace Windows logons from the endpoint to Wazuh

**Exercise code:** LOG-016.03 · **Difficulty:** 03 — Medium.

This is an independently selectable exercise; complete its explicit prerequisites first.

## Purpose

Correlate local Windows Security records with actual Wazuh documents and diagnose collection gaps.

## Lab requirements

- First install a Windows 11 Pro/Windows Server VM in the lab, or reuse the VM installed for the prerequisite. Windows is not installed by default.
- Wazuh; Kali/GuacVM. OPNsense; OVS or SONiC with the required lab LANs. Install/enrol a compatible Windows Wazuh agent and complete the preceding log exercises.

## CyberLab preparation

### Install Windows first

Install and configure an isolated Windows 11 Pro or Windows Server VM in the lab before starting (or reuse the Windows VM installed for the prerequisite). Windows is not installed by default.

### Required components and network

Use the disposable Windows VM from the Windows-logon exercise, Wazuh and Kali/GuacVM. Complete both preceding exercises first. A compatible Windows Wazuh agent and an enrolment-authorised account are required and are not installed automatically. Use the actual Wazuh data-network IP (default 192.168.2.20); allow only the installed manager's agent/enrolment ports, normally TCP1514/1515, through OPNsense. Preserve OOBM access.

### Setup before starting

Record Wazuh/agent versions and use the installed dashboard's Deploy new agent wizard for Windows and the actual manager address. Review and run its generated administrator PowerShell installation/enrolment command on the Windows VM, not the host. Record the real service name and agent identity; start the agent. Back up ossec.conf and inspect the existing Security/eventchannel input before adding or editing anything.

### Ready check and reset

Check connected status, UTC clocks, agent runtime logs and the locally generated 4624/4625 baseline. Recreate the temporary account/audit setup from the first exercise if it was retired. A connected agent is not proof of collection. Restore only your temporary input changes, restart the actual service and remove the test account/restore audit policy when finished; retain a shared agent unless told otherwise.

## Prerequisites and progression

**Required knowledge:** Windows Security records, Wazuh agents, UTC and basic network troubleshooting.

**Complete first:** [Find successful and failed Windows logons](../LOGIN-EVENTS/README.md); [Wazuh: trace the log chain](../../WAZUH-LOG-CHAIN/README.md)

**Recommended before:** None.

**Continue with:** [Correlate a lab incident timeline](../../INCIDENT-TIMELINE/README.md)

## Tasks

1. Record Windows hostname, IP, agent ID/name, manager address, installed versions and UTC time. Verify agent installation with `Get-Service | Where-Object DisplayName -Match 'Wazuh'` and record the actual `Name`; do not assume service names from an older guide. Use the official Windows-agent deployment source below if the dashboard wizard is unavailable.
2. Inspect the installed agent directory (commonly `C:\Program Files (x86)\ossec-agent`) and `ossec.conf`. Back it up to your private evidence folder. Security is normally already collected: do not add a duplicate input. Inspect any query/exclusions. If Security is absent, add this block inside the existing `ossec_config` and restart the actual recorded service as administrator with `Restart-Service -Name <actual-name>`:

```xml
<localfile>
  <location>Security</location>
  <log_format>eventchannel</log_format>
  <query>Event/System[EventID=4624 or EventID=4625]</query>
</localfile>
```

If an existing input excludes your test IDs, have the instructor approve the narrow change rather than replacing the entire configuration. Check `ossec.log` for errors after restart.

3. Set a new observation start time and repeat the first exercise's controlled incorrect/correct login sequence. Find the new local record IDs and export only the test user's records using that exercise's helper and a fresh CSV filename.
4. In Wazuh Threat Hunting (or the installed version's equivalent event search), select this agent and an appropriate time window. Open one Windows event's JSON and discover its event-ID, account, record-ID and computer fields. Common names include `data.win.system.eventID`; use actual fields, not a copied query. Search for both 4624 and 4625 and match account, record ID/computer and UTC.
5. Make a two-row chain: generated action → local record → configured agent input → matching Wazuh document → rule/alert if any. Record transport/ingestion delay. A raw event can be collected without producing an alert; alert-only indexes do not prove all events were discarded.
6. If either record is absent, locate the first unproven stage: local audit generation, input/query, agent transport, manager decoding/rules, retention/index or dashboard time filter. Check the actual logs and index available in this lab. Do not enable global archives or weaken rules just to obtain a screenshot. Resolve missing visibility with the instructor and report it as incomplete, not a passed result.

## Evidence and acceptance

Submit one matched success and one matched failure, the input/service checks and a justified diagnosis of one possible gap. Distinguish your known benign test from evidence of hostile activity. Full completion requires matching Wazuh documents, not only a green agent icon. Sanitise tokens, credentials and unrelated users.

## Cleanup

Restore the saved agent configuration if changed and restart the actual service. Remove only the test account and restore its audit policy following the first exercise. Keep the agent if it is shared. Delete private raw exports only after the required evidence is safely retained.

## Learning paths and curriculum

**Paths:** Log analysis, detection and incident response; Defensive security and hardening. See the [learning-path overview](../../README.md#learning-paths).

- **H5 / Endpoint Security 3 / goals 2**. [Curriculum source](https://cyber-otter-be5.notion.site/429b5effe0a880dabedfd659cfae4767).
  - 2: Lærlingen kan overvåge og analysere endpoint-logs samt anvende data fra EDR, SIEM, XDR og SOC til at identificere mistænkelig aktivitet.
- **H5 / Detection and Response 2 / goals 1**. [Curriculum source](https://cyber-otter-be5.notion.site/429b5effe0a880dabedfd659cfae4767).
  - 1: Lærlingen kan identificere indikatorer på kompromittering, anvende loganalyse og gennemføre forensic analyser for at identificere sikkerhedstrusler.

**Partial coverage:** Correlate endpoint logon records with SIEM documents and diagnose generation, collection and indexing gaps without claiming every collected event is an alert. This is not certification of the complete objective.

## Sources and validation status

- [Wazuh: Windows agent deployment](https://documentation.wazuh.com/current/installation-guide/wazuh-agent/wazuh-agent-package-windows.html)
- [Wazuh: event-channel collection](https://documentation.wazuh.com/current/user-manual/capabilities/log-data-collection/configuration.html)
- [IU: standard logs](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-3/dag-1-session-1/opgave0.md)

Independently authored teaching material; source/version references were reviewed on 2026-12-13. Publication and automated asset checks are not a completed classroom lab. The Danish manual verification field starts at **Kontrolleret = Nej**; only the instructor changes it after verification.

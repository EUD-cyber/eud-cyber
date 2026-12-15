# MrNobody Standalone file integrity phases

Run the phase script locally on an enrolled Linux or Windows endpoint. Python
3.10+ and a running Wazuh agent connected to the lab manager are required. The
same script ships with MrNobody as `/opt/nordic-attack/scripts/fim-phase.py` and
can be copied from `scripts/fim-phase.py` to an enrolled Windows VM. Install and
enrol a Windows VM separately when testing Windows. Use the same local account
for preparation, the run, verification and cleanup.

| Phase | Synthetic activity | Evidence in Wazuh | MITRE ATT&CK context |
|---|---|---|---|
| FIM-01 | Modify a baseline inventory file and create an adjustment file | Modified and added events with SHA-256 values | [T1565.001 Stored Data Manipulation](https://attack.mitre.org/techniques/T1565/001/) |
| FIM-02 | Delete a baseline exercise artifact | Deleted event with the previous SHA-256 value | [T1070.004 File Deletion](https://attack.mitre.org/techniques/T1070/004/) |

ATT&CK describes the behavior these fixtures represent. A file alert alone
does not establish attacker intent or identify the user or process responsible.
Only files generated under the current user's `mrnobody-fim-lab/files` are
changed. There are no network actions or administrator steps in the phase itself.

## Prepare the endpoint

From the folder containing `fim-phase.py`, run `python3 fim-phase.py init` on
Linux or `py -3 fim-phase.py init` in Windows PowerShell. Use the absolute
`watch_path` from the output to configure Wazuh FIM on that endpoint. Add an entry
inside its existing `<syscheck>` block, using the installed agent version's
[configuration reference](https://documentation.wazuh.com/current/user-manual/reference/ossec-conf/syscheck.html).
Use the printed path in place of `WATCH_PATH`:

```xml
<directories realtime="yes" check_all="yes">WATCH_PATH</directories>
```

Common local configuration locations are `/var/ossec/etc/ossec.conf` on Linux
and `C:\Program Files (x86)\ossec-agent\ossec.conf` on Windows. The instructor
can use central agent configuration instead. Follow the normal administrator
procedure for applying configuration, restart the affected agent if required,
and verify that it returns to Active. Confirm that file creation events are
enabled in the manager if using FIM-01. Use the path only for synthetic files.
See [Wazuh real-time directory monitoring](https://documentation.wazuh.com/current/user-manual/capabilities/file-integrity/basic-settings.html).

## Run and collect evidence

On Linux, use the commands below. On Windows PowerShell, replace `python3` with
`py -3`. Start with either phase and substitute the ID printed by `prepare`:

```text
python3 fim-phase.py prepare FIM-01
python3 fim-phase.py run RUN_ID
python3 fim-phase.py verify RUN_ID --agent-id AGENT_ID --alerts alerts.ndjson
python3 fim-phase.py cleanup RUN_ID
```

1. After `prepare`, check Wazuh File Integrity Monitoring for the baseline file
   with that run ID before executing `run`. If FIM started after preparation,
   wait for the initial inventory to show the file. Compare the endpoint and
   dashboard clocks if event timestamps disagree. FIM-02 must have a known
   baseline before it removes its fixture.
2. After `run`, find the expected events in the Wazuh dashboard by agent, time
   and file path. Record each event type, rule ID, alert ID and available
   SHA-256 values. Compare them with the phase JSON. `completed` means the script
   made its local file changes. Wazuh evidence is a separate result.
3. Save the original alert JSON for the run as one JSON document, a JSON array,
   or NDJSON (one complete JSON object per line). A search response with
   `hits.hits` and `_source` is also accepted. Use the full alert fields,
   including `timestamp`, `agent.id`, `id`, `rule.level`, `syscheck.path`,
   `syscheck.event`, and the relevant `syscheck.sha256_before`/`sha256_after`.
   Use the Wazuh agent ID with leading zeros if present. Export only the relevant
   alerts, up to 4 MiB. A dashboard CSV table omits evidence fields.
4. `verify` returns exit 0 only when all expected events have matching alert
   records. Exit 2 means some Wazuh evidence is missing. Recheck the agent,
   baseline, time and original Wazuh fields. `matched` describes the supplied
   export, so the instructor should check provenance in Wazuh before crediting it.
5. After saving the evidence, `cleanup` removes that run's remaining synthetic
   files. Cleanup events may appear in Wazuh. The JSON run record remains under
   `mrnobody-fim-lab/runs`. Prepare a new run to repeat a phase. If the process was
   forcibly killed, confirm the PID in the run's `.lock` is no longer active
   before removing that lock and cleaning up its files.

## Scenario integration contract

The local JSON result has `schema_version`, `phase_id`, `run_id`, `endpoint`,
`mitre_attack`, `status`, UTC times, and actions with expected Wazuh event types,
paths and file hashes. `prepare` and `run` are separate so a future defensive
scenario can wait for FIM baseline confirmation. `verify` produces an independent
evidence result for the same run ID. These commands are local and available
individually. Scenario runner and Master integration are outside this release.

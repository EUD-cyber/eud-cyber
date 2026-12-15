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

## Run a phase locally

From the folder containing `fim-phase.py`, use `python3` on Linux or replace it
with `py -3` in Windows PowerShell. Run `init` once and use its `watch_path` as
an input to the student's separate Wazuh FIM setup. The script does not read or
change Wazuh configuration or query the manager. See the
[Wazuh FIM documentation](https://documentation.wazuh.com/current/user-manual/capabilities/file-integrity/).

```text
python3 fim-phase.py init
python3 fim-phase.py prepare FIM-01
python3 fim-phase.py run RUN_ID
python3 fim-phase.py cleanup RUN_ID
```

Substitute `FIM-02` to prepare a deletion run and use the ID printed by `prepare`.
Before `run`, allow the monitored endpoint to establish its baseline for the
prepared file. Run the file actions once per ID. The JSON result records local
paths, UTC timestamps, operations and available hashes under
`mrnobody-fim-lab/runs`. `completed` means the file operations ran successfully.
Students investigate their alerts in Wazuh separately.

Use `cleanup` after saving the results. It removes only that run's unchanged
synthetic fixtures and retains the JSON record. Prepare a new run to repeat a
phase. If the process was forcibly killed, confirm the PID in the run's `.lock`
is inactive before removing the lock and cleaning up its files.

## Scenario integration contract

The JSON result has `schema_version`, `phase_id`, `run_id`, `endpoint`,
`mitre_attack`, `status`, UTC times, and actions with expected event types,
paths and hashes. The preparation and execution steps are separate so a future
local defensive scenario can wait until the baseline is ready. This release
runs the phases individually. A student exercise and scenario integration are
follow-up work.

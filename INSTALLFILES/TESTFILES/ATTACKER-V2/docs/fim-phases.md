# P12 · File Integrity Monitoring

Open the **P12 · File Integrity Monitoring** card under **Attack Techniques**.
Choose **Create**,
**Modify** or **Delete** and enter a relative test file path such as
`lesson/inventory.txt`. Use **Prepare watched folder** before configuring Wazuh.
Check **Machine running P12** and **Full file path** before selecting **Run P12**.
The form runs on the MrNobody VM. The default watched directory is
`/opt/nordic-attack/data/mrnobody-fim-lab/files`.
Use the **CLI** section to download the same script and run it on a separate
Windows or Linux endpoint with Python 3.10 or later.

| P12 action | Synthetic activity | Evidence in Wazuh | MITRE ATT&CK context |
|---|---|---|---|
| Create / Modify | Create a test file or modify one previously created through P12 | Added or modified event with SHA-256 values | [T1565.001 Stored Data Manipulation](https://attack.mitre.org/techniques/T1565/001/) |
| Delete | Delete a file previously created through P12 | Deleted event with the previous SHA-256 value | [T1070.004 File Deletion](https://attack.mitre.org/techniques/T1070/004/) |

ATT&CK describes the behavior these fixtures represent. A file alert alone
does not establish attacker intent or identify the user or process responsible.
Use Create before modifying or deleting the same path. Wait until the file is
visible in the monitored baseline before the next action. Use Delete to remove
the file after the exercise. Existing files and externally changed test files
are protected. Each action returns its own run ID and preserves the report.

## Run a phase locally

On the MrNobody VM, use the installed CLI to target the same workspace as the
GUI. Run under the account that owns that workspace:

```bash
sudo mrnobody run 12 --action create --path 'lesson/inventory.txt'
```

From the folder containing `fim-phase.py`, use `python3` on Linux or `py -3` in
Windows PowerShell. With the default workspace, `init` prints the watched
`mrnobody-fim-lab/files` directory under the current user's home. Use
`--workspace DIRECTORY` before the command to use another dedicated base
directory. A CLI user with permission to administer the installed MrNobody
workspace can use `--workspace /opt/nordic-attack/data` to work on the same
test files as the GUI. The script performs the file actions and records the
result. Students configure and investigate events in Wazuh separately.
[Wazuh FIM documentation](https://documentation.wazuh.com/current/user-manual/capabilities/file-integrity/).

```text
python3 fim-phase.py init
python3 fim-phase.py file --action create --path 'lesson/inventory.txt'
python3 fim-phase.py file --action modify --path 'lesson/inventory.txt'
python3 fim-phase.py file --action delete --path 'lesson/inventory.txt'
```

The JSON result records local paths, UTC timestamps, operations and available
hashes under `mrnobody-fim-lab/runs`. `completed` means the local file operation
ran successfully. If the process was forcibly killed, confirm that the PID
inside the `.lock` is inactive before removing the stale lock.

Open **Reports** and filter for **P12 · File Integrity Monitoring** to review
runs recorded in the MrNobody VM's shared P12 workspace. **Open in Reports** on
the P12 card opens the selected run. Use the **Find in Wazuh** checklist to
record the agent name or ID, alert timestamp, rule ID and description, full file
path, event type and available SHA-256 values from the alert. Ground Truth View
shows the local path, operation and hashes for comparison. HTML and PDF exports
follow the selected view. External endpoint CLI runs retain their JSON evidence
on the endpoint.
[Wazuh FIM use cases and findings](https://documentation.wazuh.com/current/getting-started/use-cases/file-integrity.html).

Existing scripts using `prepare`, `run` and `cleanup` for older generated
FIM-01 and FIM-02 fixtures can continue using those subcommands. The `file`
subcommand records new runs as P12 and includes the actual action.

## Scenario integration contract

The JSON result has `schema_version`, `phase_id`, `run_id`, `endpoint`,
`mitre_attack`, `status`, UTC times, and actions with expected event types,
paths and hashes. The individual operations allow a future local defensive
scenario to wait until the baseline is ready. A student exercise and scenario
integration are follow-up work.

# AppSrv01 file roles and practice copies

Use the same shift report to compare read and write access under two different Linux identities. This optional setup works with either normal OVS or SONiC. It does not expose a network share, change SSH access, start containers or require a new VM.

## Administrator setup

New AppSrv01 installations from this revision receive the helper through cloud-init. No accounts or practice files are created at boot. On an existing AppSrv01, copy the reviewed helper from this repository to the VM and install it once. From the repository root on the VM:

```sh
sudo install -o root -g root -m 0755 INSTALLFILES/APPSRV01/cyberlab-files /usr/local/sbin/cyberlab-files
```

On either installation, run the following on the lab's AppSrv01 as its administrator:

```sh
sudo /usr/local/sbin/cyberlab-files init
```

The helper needs Ubuntu with Python 3, the standard local account tools and a root-owned `/srv`. It creates two locked system accounts with no login shell, no home directory and no sudo grants. Both use the dedicated primary group `cyberlab-files`. Use the existing authorised administrator session for the role checks below. Do not share administrator credentials or grant students unrestricted sudo access.

| Path under `/srv/cyberlab/` | Purpose |
| --- | --- |
| `shift-reports/shift-report.csv` | Shared original, owned by `operations:cyberlab-files`, mode `0640`. The two example readings are synthetic. |
| `risk-management/<id>/shift-report.csv` | Separate practice copy with one intentional permission error, created only on request. |
| `monitoring/`, `backup/`, `recovery/`, `exercise-data/` | Empty directories reserved for later lab activities. No agent, backup or recovery job is enabled here. |

The directories are root-owned with mode `0750`. Neither role can replace, rename or delete files there. Save edits in place. Editors that replace a file by renaming a temporary file will fail even for the owner. Use only synthetic or approved lab data. The two roles are shared within a lab. Copy IDs separate practice files, but do not provide isolation between people using the same account.

## Check the shared original

Run all four checks on the same path. Each invocation runs under the indicated Unix identity. The write checks ask the kernel to open the existing file for writing without truncation or changes to its contents.

```sh
report=/srv/cyberlab/shift-reports/shift-report.csv
sudo -u operations -- cat "$report"
sudo -u operations -- python3 -c 'import sys; open(sys.argv[1], "r+b").close()' "$report"
sudo -u employee -- cat "$report"
sudo -u employee -- python3 -c 'import sys; open(sys.argv[1], "r+b").close()' "$report"
```

Expect the first three commands to succeed. The last must fail with `PermissionError`. A missing file, unavailable account or sudo failure is a setup problem. For an actual note edit, preserve both readings, save in place and reopen the same file under each role. Record the observed contents separately from the permission checks.

## Prepare a practice copy

Populate the shift report with the current exercise data before copying. Use a fresh ID for each attempt, for example `learner1`. IDs contain 1–32 lowercase letters, digits, underscores or hyphens and must start with a letter or digit.

```sh
sudo /usr/local/sbin/cyberlab-files copy learner1
report=/srv/cyberlab/risk-management/learner1/shift-report.csv
stat -c '%U %G %a %n' "$report"
```

Repeat the four checks above with this new value of `report`. Both roles can initially write to this copy. The original keeps its previous contents and mode. Log the before state and obtain the exercise's change approval. On the practice copy only, the file owner can then remove the extra group write permission.

```sh
sudo -u operations -- chmod g-w "$report"
```

Repeat all four checks and compare the results with the shared original. Confirm that the last accepted note is intact after the rejected save.

| File state | operations read | operations write | employee read | employee write |
| --- | --- | --- | --- | --- |
| Shared report | Yes | Yes | Yes | No |
| New practice copy · 0660 | Yes | Yes | Yes | Yes |
| Corrected practice copy · 0640 | Yes | Yes | Yes | No |

For optional practice with risk assessment and a documented change, see [GRC-002.03](../../EXERCISES/PATH/GRC/GRC-002.03/README.md) and its prerequisites. Use a separate practice copy for that activity.

## Reuse and recovery

- Repeating `init` verifies the managed accounts and shared original. Repeating `copy` with the same ID preserves existing work and the corrected permissions. Choose a new ID to repeat the exercise.
- Setup stops if an unrelated account, group or directory conflicts with the initial names. Never remove an existing account to make room. Use an isolated lab instance.
- A failed first setup can leave a partial directory or accounts. Inspect the error as the administrator. The helper does not adopt unknown state, delete data or roll back changes to unrelated files. Use the clean lab snapshot for a full reset after preserving required evidence.

## Maintainer verification

Run `python3 INSTALLFILES/tests/installer/test_appsrv_file_roles.py -v` with PyYAML to check the rendered cloud-init payload. The account test skips by default. Run it only in a fresh disposable Linux container with Python 3, PyYAML and the Ubuntu account tools, as container root with `CYBERLAB_DISPOSABLE=1`. Mount the repository read-only and use temporary, private `/etc` and `/srv` directories. Never set that flag on a deployed lab or workstation.

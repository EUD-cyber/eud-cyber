# LOG-015.01 · Find successful and failed Windows logons

**Exercise code:** LOG-015.01 · **Difficulty:** 01 — Easy.

This is an independently selectable exercise; complete its explicit prerequisites first.

## Purpose

Generate a small controlled login baseline and analyse Security events by named XML fields.

## Lab requirements

- First install Windows 11 Pro or Windows Server as a VM in the lab; Windows is not installed by default.
- Prepare local administrator access, a snapshot, Windows PowerShell and Event Viewer. Wazuh is not required for this local-log exercise.

## CyberLab preparation

### Install Windows first

Install and configure an isolated Windows 11 Pro or Windows Server VM in the lab before starting (or reuse the Windows VM installed for the prerequisite). Windows is not installed by default.

### Required components and network

An instructor-supplied disposable Windows 11 Pro or Windows Server VM, local administrator access, Windows PowerShell 5.1 (64-bit) and Event Viewer are required. Windows is not included in the standard CyberLab installer; use a legally supplied/evaluation image approved by the school. Do not run these commands on your everyday PC, a domain controller or a shared managed endpoint. Wazuh is not needed for this exercise.

### Setup before starting

Take a VM snapshot. Keep the existing administrator session open, record time and inspect the local account-lockout policy with net accounts. Use a fresh private folder, back up audit policy and create only the temporary local account described below. Do not override domain policy; a managed VM requires the instructor to provide an appropriate test environment.

### Ready check and reset

Verify that auditing success/failure for the Logon subcategory is enabled and Security events can be read. Use only two deliberate password failures when the account-lockout threshold permits them; otherwise agree a smaller test. Save evidence, close the test user's shell, remove only that account and restore the saved audit policy or the snapshot.

## Prerequisites and progression

**Required knowledge:** Basic Windows users, PowerShell and event timestamps.

**Complete first:** None.

**Recommended before:** None.

**Continue with:** [Trace Windows logons from the endpoint to Wazuh](../LOG-016.03/README.md)

## Tasks

1. In an elevated 64-bit Windows PowerShell on the disposable VM, run the setup below. The GUID selects the Logon audit subcategory independently of Windows display language. If any command fails, resolve it before generating events; do not overwrite a previous audit backup.

```powershell
New-Item -ItemType Directory -Path "$env:USERPROFILE\cyberlab-login" -ErrorAction Stop
Set-Location "$env:USERPROFILE\cyberlab-login"
hostname
Get-Date -Format o
net accounts
auditpol /backup /file:audit-before.csv
auditpol /set /subcategory:"{0CCE9215-69AE-11D9-BED3-505054503030}" /success:enable /failure:enable
if (Get-LocalUser -Name CyberLabLogin -ErrorAction SilentlyContinue) { throw 'Choose a clean lab snapshot; test user already exists.' }
$testPassword = Read-Host 'New lab-only password' -AsSecureString
New-LocalUser -Name CyberLabLogin -Password $testPassword -Description 'Temporary CyberLab login exercise'
Add-LocalGroupMember -SID 'S-1-5-32-545' -Member CyberLabLogin
$since = Get-Date
```

2. From the same PowerShell invoke the following command twice with a deliberately incorrect password, then once with the correct password. Stop earlier if the lockout policy requires it. Record the attempt times. Never add `/savecred`; keep the original administrator session open.

```powershell
runas /user:.\CyberLabLogin cmd.exe
```

Close the newly opened test-user command prompt with `exit`. A failure to start cmd.exe is not automatically a password failure: preserve the error and inspect the actual Security record.

3. Open `eventvwr.msc` → Windows Logs → Security. Filter on IDs `4624,4625` and your time window. Open Details → XML. Identify `TargetUserName`, `LogonType`, the outcome and record ID for your test account. Other background logons are not your attempts. A local logon may have no source IP.
4. Run the query/export below in the original PowerShell. Inspect the downloaded helper before running it; its XML field names avoid parsing translated message text. If school execution policy blocks it, use the displayed Get-WinEvent command and Event Viewer, or ask for an approved execution method; do not change machine policy.

```powershell
Get-WinEvent -FilterHashtable @{LogName='Security'; Id=4624,4625; StartTime=$since} -MaxEvents 20 | Select-Object TimeCreated,Id,RecordId
Invoke-WebRequest -UseBasicParsing https://raw.githubusercontent.com/EUD-cyber/eud-cyber/main/INSTALLFILES/TESTFILES/WINDOWS-LOGIN/Export-LoginEvents.ps1 -OutFile Export-LoginEvents.ps1
Get-Content .\Export-LoginEvents.ps1
.\Export-LoginEvents.ps1 -UserName CyberLabLogin -Since $since -CsvPath .\login-events.csv
```

5. Match at least one failure and one success between Event Viewer and your table. Explain whether these known training failures indicate compromise. Record the actual logon type rather than assuming this was an RDP or network login. Missing events require checking the audit subcategory, clock, account and service used; do not invent rows.

## Evidence and acceptance

Submit the test method, permitted failure count, timestamps/UTC, event IDs, record IDs, account and actual logon type. Include a sanitised XML example or the filtered CSV and distinguish observation from interpretation. Do not export the entire Security log or include passwords.

## Cleanup

Close the test-user shell, retain the evidence privately and, in the same private folder, run:

```powershell
Remove-LocalUser -Name CyberLabLogin
auditpol /restore /file:audit-before.csv
```

Restore the snapshot instead if policy was managed or the instructor requires it. Never clear the Security log. Before the next exercise, either keep an instructor-approved test snapshot or repeat this setup to recreate its inputs.

## Learning paths and curriculum

**Paths:** Log analysis, detection and incident response. See the [learning-path overview](../../../README.md#learning-paths).

- **H5 / Endpoint Security 3 / goals 2**. [Curriculum source](https://cyber-otter-be5.notion.site/429b5effe0a880dabedfd659cfae4767).
  - 2: Lærlingen kan overvåge og analysere endpoint-logs samt anvende data fra EDR, SIEM, XDR og SOC til at identificere mistænkelig aktivitet.

**Partial coverage:** Generate and analyse local endpoint logon events, distinguishing user, outcome, logon type and time. This foundation task does not itself demonstrate an EDR/SIEM deployment. This is not certification of the complete objective.

## Sources and validation status

- [Microsoft: Audit Logon](https://learn.microsoft.com/en-us/windows/security/threat-protection/auditing/audit-logon)
- [Microsoft: auditpol restore](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/auditpol-restore)
- [IU: standard logs](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-3/dag-1-session-1/opgave0.md)

Independently authored teaching material; source/version references were reviewed on 2026-12-13. Publication and automated asset checks are not a completed classroom lab. The Danish manual verification field starts at **Kontrolleret = Nej**; only the instructor changes it after verification.

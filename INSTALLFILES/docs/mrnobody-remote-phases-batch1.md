# MRN-01: P02/P03 remote batch

Base: main `474d30ddc49bf5f59d6c99c3ab16a221f2c8b765`. This batch adds **two** phases.
MRN-01 remains open until the remaining agreed phases and lab acceptance pass.

| Phase | Master support after this batch | Evidence |
|---|---|---|
| P01 Discovery | Existing bounded private-CIDR start/stop | Existing standalone report; prior live acceptance retained |
| P02 Web Discovery | Normal local form dispatched to selected Slave | Normal standalone report; offline automated acceptance |
| P03 Initial Access | Normal local form, SSH/RDP/WinRM HTTP, dispatched to selected Slave | Normal standalone report; offline automated SSH acceptance and protocol/API contracts |
| P04–P10 | Not remotely dispatched by this batch | Use the local Slave frontend |
| P11 | Existing fixed synthetic Live Lab beacon job | Existing Receiver evidence; unchanged |
| Generic scenarios / Full Incident | Not implemented remotely | Future batches |

P06 Live Lab remains a local Slave flow with Receiver reporting. This batch does
not change P06/P11 execution. Multi-Agent campaigns are separate work.

## Operator flow and parity

1. Update Master first, then Slave, using the existing updater. Restart/update
   the existing Agent job worker and verify that it loads the new files.
   Online status proves heartbeat contact, not an updated/running job worker.
2. Both Master and Slave must have explicit Lab Mode enabled for P02/P03.
   Existing per-Agent authentication and HTTPS verification remain; explicit
   Lab HTTP uses the existing Lab Mode transport exception.
3. Open **Agents → View agent → Remote jobs**. Choose **Configure P02 Web
   Discovery** or **Configure P03 Initial Access**.
4. The existing Attack Techniques form opens with **Run on Slave: name · ID**.
   It is the same renderer, fields and Dry Run as on the Slave. P03 accepts the
   existing SSH, RDP and WinRM HTTP choices, including custom port, username and
   execution-time password. No new account/profile configuration is required.
5. Choose **RUN P02/P03 ON SLAVE** or **DRY RUN**. Return to that Agent's Remote
   jobs for status, **Stop this job**, and the synchronized normal phase report.
   Job ID equals incident ID. Report arrival can lag the terminal job state.

The Agent calls the exact local `api_run_phase` function and installed runner
under a local request context. Only the trusted internal incident ID is supplied
outside the normal form data. Master never calls its local execution endpoint.
The shared local execution lock prevents overlap with local Slave runs.
Parameters are validated on Master and Agent using the existing phase metadata
and scenario validator. Unsupported phases, commands, paths and extra fields are
rejected. Targets remain private RFC1918 IPv4 addresses.

Normal success requires runner exit 0 and a complete standalone report matching
the job ID and phase. Inspect its authentication/service results: completed phase
execution alone is not proof of successful login or external sensor detection.
Dry Run prints the same preview as the local runner and creates no phase report;
the preview is in the Slave's existing campaign log. It does not contact targets.

## Delivery, credentials and Stop/Cleanup

The existing outbound authenticated poll/ACK flow, durable Agent journal,
at-most-once execution, 180-second Master deadline and global single-active-job
queue are retained. Runtime budget is at most 100 seconds, reserving bounded
process shutdown before the Master deadline. Stop remains pending until terminal
state; offline contact/deadline alone does not prove absence of target activity.

P03 credentials are separate execution-only input, not phase parameters. The
Master keeps a bounded in-memory lease scoped to the database/job and bound
Agent. Only authenticated delivery to that Agent includes the password. Running
ACK erases the Master password; completion, queued Stop, expiry and revocation
also release it. No password is stored in SQLite, journal, job history, request
keys, browser storage, argv or reports. Protected runtime process memory still
contains the password while needed by the shared local transport. The shared P03
RDP helper now supplies its password on stdin with `/from-stdin:force`, for both
local and remote runs, instead of putting `/p:password` in process arguments.
This is the only P03 transport adjustment; the local form is unchanged. The option
is supported by [FreeRDP's credential parser](https://github.com/FreeRDP/FreeRDP/blob/2.11.7/client/common/cmdline.c#L2712).
Real installed FreeRDP/RDP authentication still requires lab acceptance.

The installed Master web service is one threaded Python process. Credential
leases are deliberately process-local. Multiple web worker processes are not a
supported deployment for this batch. Master restart loses outstanding leases:
the next poll fails the job with `runtime_credentials_lost`; execution is never
requeued. Agent restart with an uncertain journal entry also fails without replay.

Lost-response retries retain the same Agent, operation, public inputs and request
key. Browser storage retains only those public values. After reload, reopen the
original Agent's retry configuration and re-enter the password. Do not create a
new request to work around an uncertain result; inspect its existing state first.

Stop/timeout/transport failure cancels the owned Slave process group, including
scanner/authentication children. The same local P02 probes and P03 read-only
authentication/identity checks create no persistent target artifacts to remove.
Logs, reports and discovery/access inventory remain available as evidence. Actual
WinRM session teardown and absence of residual target sessions require lab checks.

## Automated verification

Run from `INSTALLFILES` on Linux with the existing test dependencies:

```sh
python tests/mrnobody/remote_phases.py -v
python tests/mrnobody/remote_discovery.py -v
python tests/mrnobody/agents_jobs.py -v
python tests/mrnobody/master_jobs.py -v
python tests/mrnobody/master_admin.py -v
python tests/mrnobody/master_registry.py -v
python tests/mrnobody/agent_client.py -v
python tests/mrnobody/update_agent.py -v
python tests/mrnobody/update_nginx.py -v
sudo "$(command -v python)" tests/mrnobody/lab_mode.py -v
python tests/mrnobody/pipeline_contract.py -v
python tests/mrnobody/p06_default.py -v
python tests/mrnobody/p06_live_lab.py -v
python tests/mrnobody/p11_live_lab.py -v
python tests/mrnobody/help.py -v
python tests/mrnobody/ui.py -v
python tests/mrnobody/backend.py -v
node tests/mrnobody/remote_phases.cjs
node tests/mrnobody/agents_jobs.cjs
node tests/mrnobody/master_admin.cjs
```

Browser tests require the existing Playwright/Chromium setup. Tests use disposable
Master databases, no Agent worker and no target execution. Python tests execute
the real local phase API and installed shell/report runners with offline network
tools. They verify P02/P03 report transfer, Dry Run with no network calls, process
group timeout, password non-persistence, maximum-size Unicode credential polling,
Agent isolation, replay prevention, Stop and restart loss. They do not demonstrate
real Windows authentication or real remote cleanup.

## Required real lab acceptance — not performed by these automated tests

- Fresh ZTD and upgrades of both roles; verify the updated running worker,
  identity preservation, available new modules, and P01/fixed P11 compatibility.
- P02 against a private HTTP and HTTPS service, custom ports, closed ports and a
  non-web service. Confirm the exact selected Slave originates all probes.
- P03 separately over SSH, RDP and WinRM HTTP with valid and invalid lab
  credentials. Match service-side authentication logs, target IP/port, Agent ID,
  job/incident ID, and the synchronized standalone report.
- Dry Run for both phases: no target packets/logons, terminal preview status,
  and no normal phase report, matching local execution.
- Stop during a slow probe/authentication, deadline expiry, Master/Agent restart,
  offline Agent and network loss. Inspect process trees and Windows sessions
  independently; verify no replay or residual activity, including WinRM cleanup.
- Attempt a second Agent's delivery/report/Stop path, revoked identity and a
  simultaneous local Slave run. Confirm isolation and shared-lock rejection.
- Inspect browser storage, job database/journal, logs and synchronized reports
  for credential absence. Confirm Receiver history remains unchanged; P02/P03
  do not fabricate P06/P11 Receiver receipts or sensor detection claims.

Recommended next batch: **P04 Internal Discovery + P05 Data Staging**, after this
batch's lab acceptance. Reuse the dispatcher and local forms; first verify P04's
source/target semantics and P05's synthetic artifact ownership/cleanup boundaries.
Subsequent candidates are P06/P07, then P08/P09, with P10/full P11 contracts and
generic scenarios planned separately. Each batch requires its own review and lab
evidence; this document does not authorize implementing those future batches.

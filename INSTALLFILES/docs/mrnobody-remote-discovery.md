# MRN-01: remote P01 Discovery on one Agent

MRN-01's first acceptance slice is one existing approved phase/scenario type,
with validated parameters, idempotence, a deadline, Stop and evidence. This
implementation supports **P01 Discovery** on one registered Online Agent.
The fixed P11 beacon operation remains available with its original wire format.
Other phases, arbitrary scripts, remote scenarios and multi-Agent campaigns
are outside this slice. MRN-02 remains separate.

## Operator workflow

1. Open **Agents**, choose **View agent …**, then use **Remote jobs** in the Agent details. Use the existing administrator
   login on protected Master; explicit Lab Mode uses its automatic CSRF boundary.
2. The selected Agent is fixed for this panel. Online means heartbeat only; update the Slave
   and check its `mrnobody-agent-jobs` service before using P01.
3. Enter one canonical RFC1918 IPv4 CIDR, `/24` through `/32`, in
   **P01 private subnet (CIDR)**. Automatic interface-wide discovery is not exposed.
4. Click **Start P01 Discovery job** and confirm the selected Agent/subnet.
   The Slave polls out to Master; no inbound Slave listener/NAT mapping is added.
5. Inspect the selected Agent’s **Recent jobs**: operation, subnet, incident ID, status and deadline.
   On an ambiguous response, **Retry the same P01 request** reuses the same
   idempotence key and parameters, including after reload. Refresh never starts
   another job. The backend rejects reuse of a key with different inputs.
6. Use **Stop this job** and confirm. A queued Stop is immediately terminal;
   delivered/running Stop remains a request until acknowledged or expired.
   Only the owned process group is cancelled. Stop and reboot do not replay work.
7. **View synchronized P01 report** becomes usable after existing Agent metadata
   and report transfer. The incident ID equals the job ID. P01 success requires
   the local standalone report to be complete; job status is not sensor evidence.
   P01 is outside the P06/P11-only Detection Validation comparison.

P01 updates the Slave's ordinary discovery inventory and retains local logs and
reports. It creates no target artifacts and therefore has no target Cleanup action.
It does not automatically start subsequent phases. The shared execution lock
prevents collision with a local GUI/CLI/scheduled execution or update.

## Execution boundary and lifecycle

The new POST `/api/master/admin/phase-jobs` accepts exactly `agent_id`,
`request_key` and `parameters: {subnet: ...}`. It uses the existing global operator
authentication, Origin, CSRF, JSON bounds and job rate limit. Both Master and
Slave validate the exact parameter schema and private canonical CIDR. Commands,
paths, credentials, environment variables, auto mode and other phase IDs are
not accepted. The fixed P11 POST schema remains unchanged.

The additive SQLite migration records an allowlisted operation and immutable
parameters while preserving existing P11 rows, credentials, reports and journal.
The global single active job and 180-second Master deadline remain. Worker
journaling precedes acceptance and execution. An uncertain prior running entry
fails on restart; it is never re-executed. Lost terminal ACKs retry status only.
Stop, expiry and transport failure cancel the adapter before future polling.
An old Slave that cannot validate the new operation fails closed; mixed-version
P01 execution is not supported.

The adapter constructs a fixed argument vector for the installed
`scripts/run-phase.sh 01 --subnet CIDR`, never shell text. It clears inherited
phase/credential options, uses the shared runner lock, and requires a matching
complete standalone P01 report before success. A 100-second execution budget
is followed by at most 10 seconds of bounded TERM/KILL shutdown. The worker also
caps its budget by the remaining Master deadline. Keep VM clocks synchronized.
P01's `timeout --foreground` keeps scanner children in the cancellable process
group. No background scanner survives a handled Stop/timeout.

The worker retains an empty capability bounding set. It sets
`NMAP_UNPRIVILEGED=1`, which Nmap documents as equivalent to `--unprivileged`
([Nmap reference](https://nmap.org/book/man-misc-options.html)). This means TCP
discovery rather than privileged raw/ARP discovery; host visibility can differ
from a privileged local P01 run. The systemd sandbox grants write access only
to the existing runtime, state, logs and reports directories, alongside its
private journal. Program/configuration files remain read-only to the unit.

## Install and update

After merge, stop/finish active jobs and update **Master first, Slave second**:

```sh
sudo mrnobody update
```

Fresh ZTD downloads both new modules. The manifest distributes the adapter,
validator, queue/worker, UI and updated unit. Explicit Lab Mode repairs/enables
the updated worker unit; the updater preserves Agent identity and the Master
database and creates the required runtime directories. It does not enqueue jobs.

Protected opt-in deployments retain manual worker activation. After updating
code, install the updated sandbox unit on Slave before using P01:

```sh
sudo mkdir -p /opt/nordic-attack/runtime /opt/nordic-attack/state /opt/nordic-attack/logs /opt/nordic-attack/reports
sudo install -m 0644 /opt/nordic-attack/systemd/mrnobody-agent-jobs.service /etc/systemd/system/mrnobody-agent-jobs.service
sudo systemctl daemon-reload
sudo systemctl enable --now mrnobody-agent-jobs.service
sudo systemctl restart mrnobody-agent-jobs.service
```

## Verification and remaining live acceptance

`tests/mrnobody/remote_discovery.py` covers strict input/role/Origin/CSRF bounds,
additive migration and unchanged P11 payloads, immutable retries, uncertain
restart, deadline, missing report, Stop/transport loss and shared-lock conflict.
It runs the real installed P01 shell and report wrapper with offline `ip`/`nmap`
fixtures, verifies scanner process termination, and exercises real locally
trusted TLS polling and existing report transfer into Master SQLite. No actual
lab network is scanned by these tests.

`master_admin.cjs` covers both operations, P01 confirmation/cancellation,
lost-response and reload retry with immutable scope, shared queue controls,
report links, Stop, CSRF and responsive layouts. Existing queue, Agent,
administrator, Lab Mode, installer, update and P01 pipeline regressions also run.

Live VM testing remains separate. Before marking the roadmap completed:

- Verify fresh ZTD and updated worker/unit activation on actual Master/Slave.
- Start P01 against an explicit permitted private subnet and verify only that
  scope is scanned from the selected Slave. Compare unprivileged discovery
  results with expected host/port visibility; no hosts does not prove absence.
- Match job/incident ID, local report, synchronized metadata and Master report.
- Check a queued Stop and running Stop, worker/service restart, connectivity
  loss, deadline and a busy local execution. Verify no scanner remains active.
- Reuse a request key after a lost response and verify no second execution.
- Recheck fixed P11, existing local execution, report sync, HTTPS/NAT Origin and
  credentials/registry preservation. P01 receipts are not SIEM detections.

Record actual VM versions, job IDs and evidence. Until those checks are recorded,
the correct roadmap status after merge is **Afventer labtest**.

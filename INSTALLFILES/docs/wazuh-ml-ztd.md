# Wazuh ML provisioning and the RC2 agent download

Fresh CyberLab Wazuh installations provision the tested OpenSearch Anomaly
Detection plugins and prepare the SSH authentication-volume detector **without
starting it**. Endpoint enrollment and exercise traffic remain student/operator
tasks. This change does not install an agent on VulnSrv01 automatically.

## Versions and integrity

| Component | Pinned version/source |
| --- | --- |
| Wazuh | Existing 5.0.0 RC2 assistant and packages; internal DEB version `5.0.0-1` |
| OpenSearch / Dashboards | 3.6.0 |
| Anomaly Detection | 3.6.0.0, OpenSearch build 11832 |
| Anomaly Detection Dashboard | 3.6.0.0, Dashboard build 8857; archive filename ends in `3.6.0.zip` |
| Ubuntu agent | Official `wazuh-agent_5.0.0-rc2_amd64.deb` |

`WAZUH/ml-assets.json` records immutable build URLs and SHA256 hashes measured from
the official packages. Downloads are verified before service changes. Valid cached
assets are reused; corrupt cached files are downloaded again. Failed/partial downloads
are never passed to a plugin installer. `latest` is not used in deployment URLs.

Plugins require compatible native dependencies. The installer checks package and
engine versions, Job Scheduler, Security, Painless, plugin archive metadata and
Dashboard dependency IDs before installing. Existing incompatible plugins fail
with an error; they are not removed automatically.

Plugin installer subprocesses use umask `022`. The bootstrap's private umask `077`
is retained for credentials, caches and state. After installation, public Anomaly
Detection Dashboard code has readable files (`0644`, preserving executable bits)
and traversable directories (`0755`). Setup also repairs an already installed
compatible plugin with restrictive permissions and restarts the Dashboard when
needed. The ML health check rejects restrictive plugin permissions.

If an installation made before this repair fails with `EACCES: permission denied,
scandir .../plugins/anomalyDetectionDashboards`, run as root inside Wazuh:

```bash
systemctl stop wazuh-dashboard
chmod -R u=rwX,go=rX /usr/share/wazuh-dashboard/plugins/anomalyDetectionDashboards
systemctl reset-failed wazuh-dashboard
systemctl start wazuh-dashboard
```

Then verify HTTPS readiness and the normal Wazuh healthcheck. This repairs the
public plugin code only and does not complete a previously failed bootstrap;
inspect its log before resuming the existing setup.

## Deployment controls

Use the existing **Single VM > Wazuh** or **Big/Mini > Wazuh** flows. ML is enabled
by default for a fresh Wazuh component; disable it explicitly when needed:

```bash
export WAZUH_ML_ENABLED=0
bash install.sh
```

To prepare the SSH detector for a different endpoint hostname:

```bash
export WAZUH_ML_TARGET_HOST=vulnsrv01
bash install.sh
```

`prepare_userdata.py` embeds the helper, asset lock, importer, template and settings
in the VM's cloud-init snippet. No extra GitHub code download happens inside the guest.
The helper runs after the standard RC2 bootstrap and admin password rotation, before
the successful bootstrap marker and `First_snapshot`.

The helper is `/usr/local/sbin/wazuh5x-ml`. It checks local root-only credentials,
TLS and the Anomaly Detection API. OpenSearch 3.6 rejects detector creation when
the source stream contains no documents. ZTD therefore records a pending detector
and enables `wazuh5x-detector-prepare.timer` to retry every minute. The template is
already local, and normal Wazuh bootstrap can finish without an enrolled endpoint.
Once source documents arrive, the worker creates the hostname-scoped detector,
saves its ID and removes the pending marker. It does not
call `_start`. Re-running does not replace an operator's detector, stop a running
job or create a duplicate. Conflicting detector settings fail for manual review.

```bash
sudo /usr/local/sbin/wazuh5x-ml check
```

The normal Wazuh healthcheck includes this check. It verifies plugin loading,
the corrected agent URL code, the verified agent package cache and the prepared
detector, or an empty source with a pending marker and enabled/active retry timer.
Permission errors, invalid configurations and other API failures still fail checks.
Dashboard HTTPS readiness and a real admin login are checked by the
existing healthcheck. No network download is performed during health checks.

## Why the agent download needs a correction

The inspected RC2 Dashboard generates a production URL for an `rc2` stage because
`isWazuhPreRelease` recognizes only `alpha` and `beta`. The production package URL
returned HTTP 403 in the lab; the matching RC2 prerelease package returned HTTP 200.

The helper extends that exact predicate to include `rc`. The expected RC2 bundle
hash is pinned in the lock file. Unknown bundles are rejected rather than changed
with a broad regular expression. Both gzip and Brotli variants are regenerated,
so browsers receive the same corrected code. Original assets are backed up under
`/var/lib/wazuh5x/ml/`. An upstream package upgrade requires a new reviewed lock
and patch; the workaround must be retired when upstream fixes the release routing.

This preserves the normal **Deploy new agent** wizard, its endpoint/token selection
and its command-copy behavior. RC2 commands select the prerelease repository and
include `-rc2` in the package filename. Certificate verification remains enabled
by default; the enrollment token establishes the trust anchor.

The agent URL correction and a checksum-verified Ubuntu agent download are checked
even when ML is disabled. Other OS package URLs follow the same corrected stage
predicate, but only the Ubuntu amd64 package is downloaded and verified here.
Upstream prerelease package retention remains an external dependency.

## Detector library

See [WAZUH-DETECTION](../TESTFILES/WAZUH-DETECTION/README.md). Each detector has a
JSON template and an English README. The first detector counts SSH authentication
events per minute on a configurable hostname, using only source events to avoid
double-counting findings. ZTD saves its ID in `/var/lib/wazuh5x/ml/ssh-detector-id`.

## Fresh-install acceptance

1. Deploy one new Wazuh VM through the normal installer. Verify successful cloud-init,
   the existing Wazuh healthcheck, the ML check and the baseline snapshot.
2. Before enrolling an endpoint, verify that bootstrap succeeds with an empty
   source, a pending marker and an enabled/active retry timer. No detector should
   have been created and no synthetic events should have been indexed.
3. Use **Deploy new agent > Linux > DEB amd64**, select the reachable manager address,
   generate a token and copy the command exactly as a student would. Verify it names
   the prerelease RC2 package; run the unmodified command on a fresh VulnSrv01.
4. Enable/start the agent and confirm it is Active. Verify actual SSH events in
   `wazuh-events-v5-system-activity`, including successful and failed logins. Within
   a timer interval, verify that the pending marker disappears and exactly one
   stopped detector is present. The timer never starts training or detection.
5. Explicitly start the detector, establish baseline data, inspect initialization
   progress and run the bounded demonstration described in its README.
6. Re-run the import and healthcheck. Confirm there is one detector and the operator's
   running/stopped state has been preserved. Reboot Wazuh and verify the checks again.
7. Test `WAZUH_ML_ENABLED=0` on a separate fresh VM. Agent URL correction must still
   work; no ML plugins or detector should be installed by that configuration.

## Validation status

Manual lab evidence confirms backend and Dashboard plugin installation, the loaded
Anomaly Detection API, agent enrollment using the RC2 package, and decoded SSH events.
The manually created detector reached initialization. A trained model and successful
anomaly demonstration have **not** yet been confirmed.

Fresh-install lab evidence exposed HTTP 400 on creation against an empty source;
the pending/retry flow replaces the previous incorrect assumption that OpenSearch
accepts such creation. Live acceptance of this repair is still required.

Automated tests cover rendering, checksum/cache failures, archive dependencies,
compressed-asset consistency, repeat provisioning, detector drift/duplicates and the
empty-to-populated source transition, pending health checks and absence of automatic
start/stop calls. They do not establish that a fresh Proxmox
deployment or the student-facing command works end to end. Complete the acceptance
procedure above before declaring this installation validated for a class.

# Wazuh ML detector library

This folder contains reusable OpenSearch Anomaly Detection templates for CyberLab.
Each detector has its own folder containing `detector.json` and an English `README.md`
that explains its purpose, input data, import procedure, baseline, test and limitations.

| Folder | Purpose |
| --- | --- |
| [ssh-auth-volume](ssh-auth-volume/README.md) | Detect changes in the number of SSH authentication events per minute on one lab endpoint. |

`install-detector.py` is the shared importer. It uses the installed Wazuh Indexer CA
and the local, root-only Indexer admin credential export. When the export is absent,
it prompts for the password. Passwords and enrollment tokens are not stored in a template.

## Import a detector

Run inside the Wazuh VM as root, from this directory:

```bash
python3 install-detector.py ssh-auth-volume/detector.json --target-host vulnsrv01
```

The importer creates a detector without starting it. It does not enroll agents,
generate traffic, create Wazuh detection rules, change existing detectors, or stop
a detector that an operator has already started. Repeated imports reuse a matching
detector. Conflicting settings or duplicate names fail for manual review.

OpenSearch 3.6 refuses to create a detector while its source stream is empty.
In that case the importer returns `status: waiting_for_source_data`, a null ID
and no create/start request. Enroll the endpoint and repeat the import after
documents reach the source stream. ZTD retries this automatically as described below.
Verify SSH event collection before starting the detector.

## Download one detector when needed

The shared importer and a single detector can be downloaded independently of the
rest of CyberLab. These URLs use the repository's `main` branch after the change
has been merged. For repeatable classes, replace `main` with the reviewed commit SHA.

```bash
mkdir -p /root/WAZUH-DETECTION/ssh-auth-volume
cd /root/WAZUH-DETECTION
BASE=https://raw.githubusercontent.com/EUD-cyber/eud-cyber/main/INSTALLFILES/TESTFILES/WAZUH-DETECTION
curl -fL "$BASE/install-detector.py" -o install-detector.py
curl -fL "$BASE/ssh-auth-volume/detector.json" -o ssh-auth-volume/detector.json
curl -fL "$BASE/ssh-auth-volume/README.md" -o ssh-auth-volume/README.md
python3 install-detector.py ssh-auth-volume/detector.json --target-host vulnsrv01
```

Inspect downloaded files before running them. No service restart is needed to import
a detector into a running, compatible Anomaly Detection installation.

## Add another detector

Create a separate folder with a descriptive name. Include the OpenSearch detector
configuration in `detector.json` and document what it measures in `README.md`.
Use `__TARGET_HOST__` where the target hostname is needed. The importer validates
the hostname before rendering the JSON. Give the detector a unique name.

Document the time field, source streams, filters, aggregation, interval, ingestion
delay, expected baseline, controlled test, interpretation, false positives and
cleanup. Keep source events separate from derived findings to avoid counting the
same event twice. Templates target the pinned OpenSearch **3.6.0** engine.

## ZTD integration

Fresh Wazuh deployments include the SSH template and importer locally under
`/usr/local/share/cyberlab/wazuh-ml/`. With ML enabled, ZTD creates the detector
once source documents exist but never submits a start job. An empty stream leaves
`/var/lib/wazuh5x/ml/ssh-detector.pending`; the enabled
`wazuh5x-detector-prepare.timer` retries every minute, including after a reboot.
After creation the pending marker is removed and subsequent timer activations
skip the worker. The prepared ID is saved in:

```text
/var/lib/wazuh5x/ml/ssh-detector-id
```

See [Wazuh ML deployment](../../docs/wazuh-ml-ztd.md) for plugin versions,
installation controls, agent download handling and acceptance tests.

# SSH authentication volume

## What this detector does

This is a local, CPU-based OpenSearch Random Cut Forest (RCF) anomaly detector.
It learns the volume of SSH authentication events on one endpoint and identifies
changes from that learned pattern. It is intended for a visual CyberLab lesson
comparing machine-learning anomaly detection with Wazuh rule-based findings.

The input is a **count of authentication events per minute**. A login attempt can
produce multiple log records. The detector does not count unique login attempts
or users, and an anomaly score does not establish that an attack occurred.

## Input data and settings

| Setting | Value |
| --- | --- |
| Source data stream | `wazuh-events-v5-system-activity` |
| Time field | `@timestamp` (ingestion time) |
| Endpoint | `wazuh.agent.host.hostname = __TARGET_HOST__` |
| Process | `process.name = sshd` |
| Event category | `event.category = authentication` |
| Feature | Value count of `wazuh.agent.id` |
| Detector interval | 1 minute |
| Ingestion window delay | 1 minute |
| Shingle size | 4 intervals |
| Missing data | Fill with zero |

The hostname selector works independently of the agent's numeric enrollment ID.
The default target is `vulnsrv01`. An agent enrolled with another display name can
still match if its reported host hostname is `vulnsrv01`.

Both successful and failed authentication events are included. A decoded failed
login in the lab had `event.action=authentication-failure`,
`event.outcome=failure` and `event.reason=Failed password`.
Connection-close messages with category `network` are excluded.

The detector reads source events only. `wazuh-findings-v5-*` contains derived
rule findings and is used separately for comparison in Threat Hunting.

## Import and start

From the library directory, run as root inside the Wazuh VM:

```bash
python3 install-detector.py ssh-auth-volume/detector.json --target-host vulnsrv01
```

The returned detector ID identifies the prepared detector. Importing does **not**
start training or detection. The source stream must contain at least one document;
otherwise the importer returns `waiting_for_source_data` with a null ID. Repeat
the import after agent data arrives, or let the ZTD retry timer do this automatically.

After enrolling the Wazuh agent on VulnSrv01, confirm that successful and failed
SSH authentication events reach the source stream. Then explicitly start the
detector in **OpenSearch Plugins > Anomaly Detection > Detectors**, or use:

```bash
DETECTOR_ID='ID returned by the importer'
curl --fail --cacert /etc/wazuh-indexer/export/ca.pem --user admin \
  -X POST "https://127.0.0.1:9200/_plugins/_anomaly_detection/detectors/$DETECTOR_ID/_start"
```

Enter the Indexer admin password at the prompt. With ZTD, the ID is also available
from `/var/lib/wazuh5x/ml/ssh-detector-id`.

## Baseline and controlled demonstration

1. Verify clock synchronization and event delivery. Observe a normal SSH login
   and a deliberate failed login in Threat Hunting before relying on ML results.
2. Start the detector and maintain a documented, low-volume pattern of normal
   SSH activity. Record the baseline period. A few isolated logins may not provide
   enough observations for initialization. Do not mix the later test burst into
   the intended normal baseline.
3. Check **Real-time results** and the profile API. Initialization depends on
   available observations and gaps; a running job does not prove a trained model.
   Zero-filled gaps can reduce confidence and must not hide an ingestion outage.
4. Once initialized, run a small, bounded series of deliberate SSH login failures
   from MrNobody to VulnSrv01. Use only the isolated lab target. Record start/end
   times and the number of attempts. This template does not run attack traffic.
5. Return to the baseline pattern. Compare the input feature chart, anomaly grade,
   confidence and Wazuh findings over the same time range.

The demonstration must show observed results, including the possibility of no
anomaly. Confidence is a model confidence estimate, not classification accuracy.
Capture false positives, missed events, ingestion delay and the limits of the
small training sample in the student's analysis.

## Inspect and stop

```bash
curl --fail --cacert /etc/wazuh-indexer/export/ca.pem --user admin \
  "https://127.0.0.1:9200/_plugins/_anomaly_detection/detectors/$DETECTOR_ID/_profile?pretty"

curl --fail --cacert /etc/wazuh-indexer/export/ca.pem --user admin \
  -X POST "https://127.0.0.1:9200/_plugins/_anomaly_detection/detectors/$DETECTOR_ID/_stop"
```

Stopping leaves the configuration and results available. Reset the lab snapshot
or explicitly remove the detector/results through OpenSearch when a clean exercise
is needed. No automatic blocking or active response is configured.

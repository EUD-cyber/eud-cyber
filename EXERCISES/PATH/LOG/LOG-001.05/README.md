# LOG-001.05 · Wazuh — SSH authentication-volume detector

**Exercise code:** LOG-001.05 · **Difficulty:** 05 — Hard.

## Lab requirements

- Wazuh; VulnSrv01 (Ubuntu); Kali01 or MrNobody as the test client. OPNsense; OVS or SONiC with the required lab LANs.
- Install/enrol a compatible Wazuh agent on VulnSrv01. The SSH anomaly task additionally requires its detector/plugin setup.

## CyberLab preparation

### Required components and network

OPNsense, GuacVM, Wazuh, VulnSrv01 and Kali01 (or MrNobody for the stated client actions). Use data-network addresses for exercise traffic; Wazuh defaults to192.168.2.20 and VulnSrv01 to192.168.1.20. Preserve OOBM management.

### Setup before starting

Wait for VM first boot/cloud-init and actual Wazuh services to finish. On VulnSrv01 verify `systemctl is-active ssh` and manually install/enroll a compatible Wazuh agent using the current dashboard wizard and the agent guide linked below. Check `systemctl is-active wazuh-agent`. The lab installer does not automatically enroll student endpoints or activate student rules.

### Ready check and reset

Record UTC time on both hosts (`date -u`), generate one deliberate failed SSH login and locate it locally and in Wazuh with correct host/agent identity. A green agent alone is insufficient. ML additionally needs matching detector files/plugins and source events; FIM needs the dedicated monitored test directory. Stop generators and remove only your own test inputs/rules afterwards.

Start with [the local-to-Wazuh log chain](../LOG-004.02/README.md). Then
complete this practical test rather than treating a running detector as proof:

1. Verify hostname/agent filters against an actual SSH event. Record event time
   and ingest time, and confirm the detector's feature counts those documents.
2. Record the chosen sampling interval and delay. Generate a consistent bounded
   baseline, inspect complete buckets and note empty/late buckets.
3. Generate one short controlled increase in failed logins from the lab client.
   Record the exact window and stop the generator afterwards.
4. Compare raw events, feature values, anomaly grade/confidence and training
   state. Explain both a result and a non-result; do not promise a fixed training
   duration or that every burst must be anomalous.
5. Compare this statistical model with your own deterministic rule idea. What
   normal behavior could trigger each method? What behavior might each miss?

Deliver a timeline, screenshots/query evidence and model limitations. Do not
reset/delete a shared detector without agreeing with the other lab users.

Select Wazuh and VulnSrv01. Enroll a compatible endpoint agent using the installed
Wazuh Dashboard **Deploy new agent** wizard; see [agent download and ML setup](../../../../INSTALLFILES/docs/wazuh-ml-ztd.md).
Then verify actual SSH events in Threat Hunting. The detector is prepared without
being started; an empty source returns `waiting_for_source_data` and ZTD retries.

If the detector files are absent, download only this exercise inside Wazuh:

```bash
mkdir -p ~/WAZUH-DETECTION/ssh-auth-volume
cd ~/WAZUH-DETECTION
BASE=https://raw.githubusercontent.com/EUD-cyber/eud-cyber/main/INSTALLFILES/TESTFILES/WAZUH-DETECTION
curl -fL --retry 3 "$BASE/install-detector.py" -o install-detector.py
curl -fL --retry 3 "$BASE/ssh-auth-volume/detector.json" -o ssh-auth-volume/detector.json
curl -fL --retry 3 "$BASE/ssh-auth-volume/README.md" -o ssh-auth-volume/README.md
sudo python3 install-detector.py ssh-auth-volume/detector.json --target-host vulnsrv01
```

Follow the [complete detector exercise](../../../../INSTALLFILES/TESTFILES/WAZUH-DETECTION/ssh-auth-volume/README.md):
start explicitly, collect a consistent low-volume baseline, then generate a small
controlled burst of failed logins from the lab. Compare the feature count,
anomaly grade, confidence and source events. Training continues while running;
initialization is not a fixed two-hour waiting period or proof of a good baseline.
Anomaly results are observations, not guaranteed attack classification.

Additional material exists in [WAZUH_LOGS](../../../../INSTALLFILES/TESTFILES/WAZUH_LOGS),
but its legacy import helper hardcodes a Wazuh 4.x agent. Do not use that helper
unchanged with the current 5.x deployment. Dataset replay requires a separately
reviewed import path; it is not installed/enrolled automatically.

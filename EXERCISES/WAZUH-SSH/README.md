# Wazuh — SSH authentication-volume detector

Select Wazuh and VulnSrv01. Enroll a compatible endpoint agent using the installed
Wazuh Dashboard **Deploy new agent** wizard; see [agent download and ML setup](../../INSTALLFILES/docs/wazuh-ml-ztd.md).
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

Follow the [complete detector exercise](../../INSTALLFILES/TESTFILES/WAZUH-DETECTION/ssh-auth-volume/README.md):
start explicitly, collect a consistent low-volume baseline, then generate a small
controlled burst of failed logins from the lab. Compare the feature count,
anomaly grade, confidence and source events. Training continues while running;
initialization is not a fixed two-hour waiting period or proof of a good baseline.
Anomaly results are observations, not guaranteed attack classification.

Additional material exists in [WAZUH_LOGS](../../INSTALLFILES/TESTFILES/WAZUH_LOGS),
but its legacy import helper hardcodes a Wazuh 4.x agent. Do not use that helper
unchanged with the current 5.x deployment. Dataset replay requires a separately
reviewed import path; it is not installed/enrolled automatically.

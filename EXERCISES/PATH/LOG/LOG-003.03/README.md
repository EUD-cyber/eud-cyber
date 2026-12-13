# LOG-003.03 · T-Pot telemetry

**Exercise code:** LOG-003.03 · **Difficulty:** 03 — Medium.

## Lab requirements

- T-Pot01; Kali01/02. OPNsense; OVS or SONiC with the required lab LANs.
- Deploy/start the optional T-Pot installation and its UI/honeypots before testing.

## CyberLab preparation

### Required components and network

Select T-Pot01 as an optional VM plus Kali and management access; deploy T-Pot through install.sh if it is absent. Wait for its own installation/containers and verify the actual listening honeypots and UI, not just VM power state. Default data IP is192.168.1.210; use your inventory if changed. Allow only the agreed lab source/ports. Check client scanning tools and run one bounded probe that appears in the actual sensor log before the main task. The optional helper download below is manual and must receive the private target explicitly.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Correlate a bounded scan with honeypot observations

1. Confirm T-Pot was selected, its actual LAN address and which honeypots are
   healthy. Record time zones and the investigation window.
2. From Kali run a bounded scan against that private T-Pot address and a small
   agreed port set. Save exact options, source address and start/end times.
3. In the installed T-Pot interface identify sensor/service events in that
   window. Find the scanning client and compare observed ports with your request
   list. A missing event may be a sensor/protocol/visibility issue.
4. Optional: run the reviewed test script with an explicit lab target. Compare
   its activity with actual independent honeypot observations; script completion
   is not detection evidence.
5. Build a short analyst timeline and explain why a honeypot interaction can be
   interesting without proving that another production service was compromised.

Deliver a scan record, matched sensor events and limitations. Stop test traffic
and restore any exercise-only changes. Do not assume SpiderFoot or another
specific optional UI is installed merely because the older course used it.
Source inspiration: [IU scanning/honeypots](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-4/dag-1/network-security-scanning.md).

- **T-Pot:** after deploying T-Pot01, optionally download
  [tpot-script.sh](../../../../INSTALLFILES/TESTFILES/tpot-script.sh) on Kali:
  `curl -fL --retry 3 https://raw.githubusercontent.com/EUD-cyber/eud-cyber/main/INSTALLFILES/TESTFILES/tpot-script.sh -o tpot-script.sh`.
  Inspect it, install missing tools and supply the actual private lab T-Pot IP
  explicitly: `bash tpot-script.sh <T-Pot-LAN-IP>`. It generates scans, web
  requests and bounded SSH attempts; correlate timestamps with honeypot logs.

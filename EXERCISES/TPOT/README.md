# T-Pot telemetry

- **T-Pot:** after deploying T-Pot01, optionally download
  [tpot-script.sh](../../INSTALLFILES/TESTFILES/tpot-script.sh) on Kali:
  `curl -fL --retry 3 https://raw.githubusercontent.com/EUD-cyber/eud-cyber/main/INSTALLFILES/TESTFILES/tpot-script.sh -o tpot-script.sh`.
  Inspect it, install missing tools and supply the actual private lab T-Pot IP
  explicitly: `bash tpot-script.sh <T-Pot-LAN-IP>`. It generates scans, web
  requests and bounded SSH attempts; correlate timestamps with honeypot logs.

# CyberLab exercises

This catalogue separates installed material, optional manual setup and planned
exercises. A deployed VM or a supplied Compose file does not prove that the
application, sensor or detection is running. Use the private lab targets and
record configuration, timestamps, observations and cleanup for each exercise.

## Available material

| Exercise | Where / availability | Learning outcome |
| --- | --- | --- |
| Juice Shop | Compose files prepared on VulnSrv01/02 in `/opt/juiceshop`; start manually | Official web-security challenges, HTTP requests and proxy logs |
| Juice Shop + WAF | Files prepared in `/opt/juiceshop-waf`; images/configuration need checking | Compare direct/proxied/WAF requests and actual rule matches |
| DVWA | Compose prepared in `/opt/dvwa` on VulnSrv01/02 | Web vulnerabilities and request analysis; validate this legacy stack before class |
| ZIP password recovery | Kali desktop `PASSWORD` folder for the provisioned users | Dictionary search, search space and ZipCrypto/AES comparison |
| Offline Wireshark | Kali desktop `wireshark` folder | HTTP/TCP analysis and supplied training PCAPs |
| Live Packet Capture | Capture-enabled GuacVM + primary SONiC | Port/VLAN selection, RX/TX, filters, saved/uploaded captures |
| Wazuh SSH anomaly detection | Optional Wazuh; endpoint agent and traffic required | Event ingestion, baseline, anomaly grade/confidence and limitations |
| Suricata | AppSrv01 `/opt/suricata`, start/configure manually | Sensor placement, rules, logs and detection evidence |
| RADIUS + LDAP | AppSrv01 `/opt/radius`, start/configure manually | Authentication and troubleshooting; not preconfigured SONiC 802.1X |
| MrNobody | Optional Standalone/Slave and separate Single Master | Controlled P01–P11 exercises, scenarios and evidence comparison |
| T-Pot | Optional T-Pot01; demo script is a separate download | Honeypot telemetry and correlation with known test activity |
| OT simulation | Optional files prepared on OT-SRV01 and AppSrv01; manual Compose start | Tank/cooling Modbus, FUXA HMI, MQTT, Node-RED and OpenPLC extension |

For files not already installed, use the repository links below or download the
named files. The examples use `main`; replace it with a reviewed commit SHA for
repeatable teaching. Inspect scripts before executing them. Docker examples run
inside the selected lab guest, not on the Proxmox host.

## Juice Shop — use the upstream exercises

Start the prepared stack on VulnSrv01 or VulnSrv02:

```bash
cd /opt/juiceshop
sudo docker compose pull
sudo docker compose up -d
sudo docker compose ps
```

Open `http://<VulnSrv-LAN-IP>:3010` from Kali. This is the port published by
CyberLab's nginx proxy. A browser on another network needs an explicit portal
HTTP connection/forwarding rule. Follow the challenges and Score Board in the
application, using Juice Shop's own teaching material:

- [Official OWASP Juice Shop project](https://owasp.org/www-project-juice-shop/)
- [Official companion guide — Pwning OWASP Juice Shop](https://pwning.owasp-juice.shop/)

Choose beginner challenges first, then compare requests, responses and proxy
logs. Use the companion guide's hints/solutions for the installed version;
CyberLab does not maintain a duplicate challenge list.

If the files are absent, download this stack first:

```bash
mkdir -p ~/cyberlab-exercises/juiceshop
cd ~/cyberlab-exercises/juiceshop
BASE=https://raw.githubusercontent.com/EUD-cyber/eud-cyber/main/INSTALLFILES/DOCKERFILES/JUICESHOP
curl -fL --retry 3 "$BASE/docker-compose.yml" -o docker-compose.yml
curl -fL --retry 3 "$BASE/default.conf" -o default.conf
sudo docker compose pull
sudo docker compose up -d
```

Stop with `sudo docker compose down` from that same directory. This retains the
named data volume; deleting volumes is a separate destructive reset. Existing
stacks use restart policies, so stop/remove containers when the exercise ends
if they must stay off after reboot.

### WAF comparison and DVWA

[Juice Shop + WAF](../INSTALLFILES/DOCKERFILES/JUICESHOP-WAF/docker-compose.yml)
publishes proxy port 3010, WAF port 3020 and direct application port 80. The
[DVWA stack](../INSTALLFILES/DOCKERFILES/DVWA/docker-compose.yml) also uses port
80. These stacks have overlapping ports/container names: stop the previous stack
with `docker compose down` before starting another. Use the corresponding
`/opt/juiceshop-waf` or `/opt/dvwa` directory.

Compare allowed/blocked requests and WAF logs rather than assuming every attack
is blocked. These legacy recipes use mutable upstream images; application/database
compatibility and WAF behavior need checking on the chosen versions. Their
presence is not a claim of a fully tested current application deployment.

For manual setup, download `docker-compose.yml` and, for the WAF stack,
`default.conf` from the linked folder using the same two-file pattern above,
substituting `JUICESHOP-WAF` or `DVWA` in BASE.

## Kali — password recovery

Open `~/Desktop/PASSWORD` in the relevant Kali desktop session. The provisioner
downloads the supplied ZIPs and [John instructions](../INSTALLFILES/TESTFILES/PASSWORD/John-readme.txt)
for the lab users. Work on copies of the supplied files, extract the ZIP hash
with `zip2john`, then use John the Ripper. Record candidate strategy, elapsed time
and whether the recovered password actually opens the archive. Compare ordinary
ZIP and AES samples; filename difficulty labels are not runtime guarantees.

Missing files can be downloaded on Kali without rebuilding the VM:

```bash
mkdir -p ~/Desktop/PASSWORD
cd ~/Desktop/PASSWORD
BASE=https://raw.githubusercontent.com/EUD-cyber/eud-cyber/main/INSTALLFILES/TESTFILES/PASSWORD
for file in John-readme.txt easy.zip simple.zip simpleAES.zip medium.zip mediumAES.zip hard.zip hardAES.zip; do
  curl -fL --retry 3 "$BASE/$file" -o "$file"
done
```

The original instructions are in Danish. See their upstream John documentation
link for options; verify `john`/`zip2john` are installed before the exercise.

## Wireshark — offline and live

Kali's `~/Desktop/wireshark` contains training captures. The source
[WIRESHARK folder](../INSTALLFILES/TESTFILES/WIRESHARK) includes
`owasp_top5_lab_traffic.pcap`, `rsasnakeoil2.cap` and its training key.
For missing material:

```bash
mkdir -p ~/Desktop/wireshark
cd ~/Desktop/wireshark
BASE=https://raw.githubusercontent.com/EUD-cyber/eud-cyber/main/INSTALLFILES/TESTFILES/WIRESHARK
for file in owasp_top5_lab_traffic.pcap rsasnakeoil2.cap rsasnakeoil2.key; do
  curl -fL --retry 3 "$BASE/$file" -o "$file"
done
```

Open a PCAP in Wireshark, identify endpoints/protocols and follow a TCP stream.
Start with `arp`, `icmp`, `dns` and `http` display filters. A supplied legacy RSA
key is not a general way to decrypt modern TLS sessions.

For live traffic, follow the [Packet Capture guide](../INSTALLFILES/CAPTURE/README.md):
select a source port, start mirroring, capture on `mirror0`, generate known
traffic, then stop. Compare Kali01/Ethernet4 with Wazuh/Ethernet32; OT-SRV01 uses
Ethernet72. Uploaded/saved capture files have their own acceptance test. Document
source, direction, time window and packet counts before drawing conclusions.

## Wazuh — SSH authentication-volume detector

Select Wazuh and VulnSrv01. Enroll a compatible endpoint agent using the installed
Wazuh Dashboard **Deploy new agent** wizard; see [agent download and ML setup](../INSTALLFILES/docs/wazuh-ml-ztd.md).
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

Follow the [complete detector exercise](../INSTALLFILES/TESTFILES/WAZUH-DETECTION/ssh-auth-volume/README.md):
start explicitly, collect a consistent low-volume baseline, then generate a small
controlled burst of failed logins from the lab. Compare the feature count,
anomaly grade, confidence and source events. Training continues while running;
initialization is not a fixed two-hour waiting period or proof of a good baseline.
Anomaly results are observations, not guaranteed attack classification.

Additional material exists in [WAZUH_LOGS](../INSTALLFILES/TESTFILES/WAZUH_LOGS),
but its legacy import helper hardcodes a Wazuh 4.x agent. Do not use that helper
unchanged with the current 5.x deployment. Dataset replay requires a separately
reviewed import path; it is not installed/enrolled automatically.

## Network, IDS and authentication exercises

- **OVS / SONiC / OPNsense:** test same-LAN connectivity, routing across LANs,
  then change lab firewall rules and compare pass/block evidence. SONiC spare-port
  VLAN changes and descriptions are documented in the [switch guide](../INSTALLFILES/SONIC/README.md).
  LAN3/OT uses VLAN300 in SONiC or its own OVS bridge. The initial lab rules allow
  cross-LAN communication and internet egress; tighten them as an exercise.
- **Suricata:** AppSrv01 includes `/opt/suricata/docker-compose.yml`, configuration
  and rule files. Inspect the configured interface (`ens18` in the supplied
  recipe) against the actual guest before starting. Confirm the sensor really
  sees the selected traffic; sharing a LAN alone does not provide all unicast
  traffic. Start/stop from `/opt/suricata` with `docker compose up -d` / `down`.
  If absent, get [the Compose file](../INSTALLFILES/DOCKERFILES/SURICATA/docker-compose.yml)
  and all three [configuration files](../INSTALLFILES/DOCKERFILES/SURICATA/suricata).
- **RADIUS / LDAP:** AppSrv01 prepares `/opt/radius` from the
  [RADIUS files](../INSTALLFILES/DOCKERFILES/RADIUS). Check client IPs, shared
  secrets, LDAP configuration and logs before starting. The folder's Compose
  file and relative `freeradius/` and `ldap/` files must be kept together. Compare
  valid/invalid authentication. This does not automatically add switch NAC.
- **IPS helper:** [testips.sh](../INSTALLFILES/TESTFILES/testips.sh) is downloaded
  to Kali's `~/Desktop/IPS`. It contains external targets. Read it and select
  approved exercise destinations; use local Juice Shop/DVWA for private-lab tests
  where applicable. A scan result does not prove IDS/IPS detection.

To retrieve the optional nested configurations, clone the repository inside the
chosen guest, then copy only the desired folder. For example, on AppSrv01:

```bash
git clone --depth 1 https://github.com/EUD-cyber/eud-cyber.git ~/cyberlab-exercises-repo
sudo mkdir -p /opt/radius
sudo cp -a ~/cyberlab-exercises-repo/INSTALLFILES/DOCKERFILES/RADIUS/. /opt/radius/
```

Inspect before starting; do not overwrite a working customized stack. Install
`git` first if absent. For repeatability, check out a reviewed commit instead of
using the changing branch tip.

## MrNobody, T-Pot and additional material

- **MrNobody:** use the frontend's Help and the [scenario guide](../INSTALLFILES/docs/mrnobody-scenario-presets.md).
  Run a bounded technique, save its report and compare with independent Wazuh or
  Suricata evidence. The [Master/Slave guide](../INSTALLFILES/docs/mrnobody-single-vm.md)
  explains deployment; [Detection Validation](../INSTALLFILES/TESTFILES/ATTACKER-V2/docs/detection-validation.md)
  explains manual NDJSON imports. Receiver acknowledgements are not detections.
- **T-Pot:** after deploying T-Pot01, optionally download
  [tpot-script.sh](../INSTALLFILES/TESTFILES/tpot-script.sh) on Kali:
  `curl -fL --retry 3 https://raw.githubusercontent.com/EUD-cyber/eud-cyber/main/INSTALLFILES/TESTFILES/tpot-script.sh -o tpot-script.sh`.
  Inspect it, install missing tools and supply the actual private lab T-Pot IP
  explicitly: `bash tpot-script.sh <T-Pot-LAN-IP>`. It generates scans, web
  requests and bounded SSH attempts; correlate timestamps with honeypot logs.
- **Optional GVM/OpenVAS:** the [manual installer](../INSTALLFILES/DOCKERFILES/OPENVAS/install.sh)
  exists but is not a default installed service or a Compose stack. It changes
  guest packages/services and runs setup. Review it on a disposable compatible
  Kali VM before use; it is not part of this OT implementation's validation.
- **Optional Windows ASR/WMI:** the [ASR test script](../INSTALLFILES/TESTFILES/ASR/ASR-WMI-Test.ps1)
  is separate material for a Windows add-on, not an installed Linux exercise.
  Review its requirements and `-Cleanup` option before running it.

## OT — process, HMI and telemetry exercises

Select **OT-SRV01** in Big/Mini or Single VM. See its
[installation guide](../INSTALLFILES/OT-SRV01/README.md). Docker/Compose and
`/opt/ot-lab/` contains the host's Compose folders and English setup guides.
No OT exercise images are pulled or containers started by VM installation.
For existing VMs, use the [manual file download instructions](../INSTALLFILES/DOCKERFILES/OT-LAB/README.md#existing-vms--manual-download).

One OT VM is used, with existing AppSrv01 reused:

| Host | Function | Traffic |
| --- | --- | --- |
| OT-SRV01 — LAN3/OT | Tank/cooling simulators; separate optional OpenPLC runtime | OT data on `192.168.3.20`, administration on OOBM |
| AppSrv01 — LAN2 | FUXA browser HMI, MQTT broker, Node-RED | HMI → OPNsense → simulator; sensor telemetry back to LAN2 |

Each exercise has its own folder so instructions can grow independently:

| Exercise | Focus |
|---|---|
| [Water tank](OT-WATER-TANK/README.md) | Read/write Modbus registers, process response and firewall evidence |
| [Cooling loop](OT-COOLING/README.md) | Automatic/manual control, heat load and alarms |
| [Visual HMI](OT-HMI/README.md) | Build a FUXA page; observe/control across network zones |
| [MQTT telemetry](OT-MQTT/README.md) | Publisher/broker/subscriber, packet inspection and disconnection |
| [Node-RED flow](OT-NODERED/README.md) | Parse telemetry, route alarm/normal messages and retain flows |
| [OpenPLC extension](OT-OPENPLC/README.md) | Explore the runtime; supply and validate your own Editor project |

The tank/cooling applications are synthetic simulators, not OpenPLC programs.
FUXA dashboards and Node-RED flows are created by students. Local container traffic
does not necessarily traverse OPNsense; LAN2 ↔ LAN3 traffic does. Each exercise
describes preparation, tasks, evidence and cleanup. Difficulty/curriculum mapping
will be added after instructor review; no unverified curriculum alignment is claimed.

# CyberLab exercises

This catalogue separates installed material, optional manual setup and planned
exercises. A deployed VM or a supplied Compose file does not prove that the
application, sensor or detection is running. Use the private lab targets and
record configuration, timestamps, observations and cleanup for each exercise.


## Exercise library

Each exercise has its own folder and README. Open it for requirements, setup/download commands, tasks and cleanup. New README pages are automatically discovered by the GuacVM Exercises tab; the Git repository is the content source.

| Exercise | Focus |
|---|---|
| [IPS helper](IPS/README.md) | Detection |
| [MrNobody scenarios](MRNOBODY/README.md) | Detection |
| [Optional GVM / OpenVAS](OPENVAS/README.md) | Detection |
| [Optional Windows ASR / WMI](ASR/README.md) | Detection |
| [Suricata IDS](SURICATA/README.md) | Detection |
| [T-Pot telemetry](TPOT/README.md) | Detection |
| [Wazuh SSH anomaly detection](WAZUH-SSH/README.md) | Detection |
| [Wazuh: trace the log chain](WAZUH-LOG-CHAIN/README.md) | Prove local events arrive before interpreting alerts |
| [Linux least privilege](LINUX-PRIVILEGES/README.md) | Validate narrow permissions and rejected actions |
| [Kali password recovery](KALI-PASSWORD/README.md) | Investigation |
| [Network segmentation](NETWORK/README.md) | Networks |
| [RADIUS and LDAP](RADIUS/README.md) | Networks |
| [Wireshark: offline and live](WIRESHARK/README.md) | Networks |
| [OT: MQTT telemetry](OT-MQTT/README.md) | Publish/subscribe across LAN2 and LAN3 |
| [OT: Node-RED flow](OT-NODERED/README.md) | Parse telemetry and route alarm messages |
| [OT: OpenPLC extension](OT-OPENPLC/README.md) | Supply and validate an Editor project |
| [OT: cooling loop](OT-COOLING/README.md) | Manual/automatic control and alarms |
| [OT: visual HMI](OT-HMI/README.md) | Build a cross-zone FUXA HMI |
| [OT: visual process and student-built detection](OT-VISUAL-PROCESS/README.md) | Observe operation, interruptions and build your own Wazuh detection |
| [OT: water tank](OT-WATER-TANK/README.md) | Modbus control and process response |
| [PCAP: Access control](WIRESHARK/ACCESS-CONTROL/README.md) | Offline evidence and investigation limits |
| [PCAP: Injection attempts](WIRESHARK/INJECTION/README.md) | Offline evidence and investigation limits |
| [PCAP: Misconfiguration and probing](WIRESHARK/MISCONFIGURATION/README.md) | Offline evidence and investigation limits |
| [PCAP: Network scanning](WIRESHARK/SCANNING/README.md) | Offline evidence and investigation limits |
| [PCAP: Plaintext authentication](WIRESHARK/PLAINTEXT/README.md) | Offline evidence and investigation limits |
| [Container SBOM and vulnerability triage](SBOM/README.md) | Compare inventories and assess actual applicability |
| [Juice Shop](JUICESHOP/README.md) | Web security |
| [Juice Shop: DevTools and web proxy](WEB-PROXY/README.md) | Inspect requests, sessions and scanner findings |
| [WAF and DVWA](WEB-WAF-DVWA/README.md) | Web security |

## Preparation

Provision only the components needed for the chosen exercise. Missing optional files can be retrieved using the commands in that exercise. Examples use `main`; use a reviewed Git commit for repeatable lessons. Run guest commands on the indicated VM, not the Proxmox host. Review scripts and target only the private lab.

OT files are prepared on OT-SRV01 (LAN3) and AppSrv01 (LAN2), but exercise containers do not start automatically. See [OT Compose setup and existing-VM download instructions](../INSTALLFILES/DOCKERFILES/OT-LAB/README.md). Tank/cooling are synthetic simulators; OpenPLC requires a separate project.

## Evidence and curriculum

Save configuration, timestamps, observations, captures and cleanup results. A supplied stack or successful deployment does not prove a running sensor or a detection. Difficulty labels and verified cyber curriculum objectives can be added in metadata after instructor review; no unverified mapping is claimed.

## Maintain this library

Add `EXERCISES/<topic>/README.md` (nested subtopics are supported). The portal discovers it without a frontend change. Metadata is optional; read the [authoring and sync guide](../INSTALLFILES/docs/exercises-portal.md) for titles, categories and update/offline behavior.

## Sources and further development

Several concrete tasks are independently written adaptations inspired by [Alexandra Instituttet / IU-kursus](https://github.com/alexandrainst/IU-kursus); individual pages link to the relevant source. Older course UI paths, addresses and Wazuh4.x assumptions are not installation guarantees for this lab. Use the actual installed versions and prove collection/detection. Further IU tasks and links from future Notion H3/H4/H5 courses are roadmap work; no validated curriculum mapping is claimed.

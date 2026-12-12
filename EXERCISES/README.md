# CyberLab exercises

This catalogue separates installed material, optional manual setup and planned
exercises. A deployed VM or a supplied Compose file does not prove that the
application, sensor or detection is running. Use the private lab targets and
record configuration, timestamps, observations and cleanup for each exercise.


## Exercise library

Each exercise has its own folder and README. Open it for requirements, setup/download commands, tasks and cleanup. New README pages are automatically discovered by the GuacVM Exercises tab; the Git repository is the content source.

| Exercise | Focus |
|---|---|
| [Juice Shop](JUICESHOP/README.md) | Web security |
| [WAF and DVWA](WEB-WAF-DVWA/README.md) | Web security |
| [Kali password recovery](KALI-PASSWORD/README.md) | Investigation |
| [Wireshark: offline and live](WIRESHARK/README.md) | Networks |
| [Wazuh SSH anomaly detection](WAZUH-SSH/README.md) | Detection |
| [Network segmentation](NETWORK/README.md) | Networks |
| [Suricata IDS](SURICATA/README.md) | Detection |
| [RADIUS and LDAP](RADIUS/README.md) | Networks |
| [IPS helper](IPS/README.md) | Detection |
| [MrNobody scenarios](MRNOBODY/README.md) | Detection |
| [T-Pot telemetry](TPOT/README.md) | Detection |
| [Optional GVM / OpenVAS](OPENVAS/README.md) | Detection |
| [Optional Windows ASR / WMI](ASR/README.md) | Detection |
| [OT: water tank](OT-WATER-TANK/README.md) | Modbus control and process response |
| [OT: cooling loop](OT-COOLING/README.md) | Manual/automatic control and alarms |
| [OT: visual HMI](OT-HMI/README.md) | Build a cross-zone FUXA HMI |
| [OT: MQTT telemetry](OT-MQTT/README.md) | Publish/subscribe across LAN2 and LAN3 |
| [OT: Node-RED flow](OT-NODERED/README.md) | Parse telemetry and route alarm messages |
| [OT: OpenPLC extension](OT-OPENPLC/README.md) | Supply and validate an Editor project |
| [Wazuh: trace the log chain](WAZUH-LOG-CHAIN/README.md) | Prove local events arrive before interpreting alerts |
| [Juice Shop: DevTools and web proxy](WEB-PROXY/README.md) | Inspect requests, sessions and scanner findings |
| [Container SBOM and vulnerability triage](SBOM/README.md) | Compare inventories and assess actual applicability |
| [Linux least privilege](LINUX-PRIVILEGES/README.md) | Validate narrow permissions and rejected actions |
| [OT: visual process and student-built detection](OT-VISUAL-PROCESS/README.md) | Observe operation, interruptions and build your own Wazuh detection |
| [PCAP: Plaintext authentication](WIRESHARK/PLAINTEXT/README.md) | Offline evidence and investigation limits |
| [PCAP: Injection attempts](WIRESHARK/INJECTION/README.md) | Offline evidence and investigation limits |
| [PCAP: Access control](WIRESHARK/ACCESS-CONTROL/README.md) | Offline evidence and investigation limits |
| [PCAP: Misconfiguration and probing](WIRESHARK/MISCONFIGURATION/README.md) | Offline evidence and investigation limits |
| [PCAP: Network scanning](WIRESHARK/SCANNING/README.md) | Offline evidence and investigation limits |
| [Wazuh file integrity monitoring](WAZUH-FIM/README.md) | Trace file changes and build a narrowly scoped detection |
| [Correlate a lab incident timeline](INCIDENT-TIMELINE/README.md) | Connect scanning, web, SSH and sudo evidence across sensors |
| [DNS filtering and firewall policy](DNS-FILTERING/README.md) | Compare name resolution with connection enforcement |
| [ARP observation and controlled manipulation](NETWORK/ARP/README.md) | Observe neighbor changes and validate a limited mitigation |
| [Publish a service with a zone policy](NETWORK/SERVICE-PUBLISHING/README.md) | Validate NAT and a least-access traffic matrix |
| [LDAP user lifecycle through RADIUS](RADIUS/USER-LIFECYCLE/README.md) | Create, test and disable an exercise identity |
| [Authentication versus authorization](RADIUS/AUTHORIZATION/README.md) | Prove which operations an authenticated identity may perform |
| [Juice Shop business logic and role enforcement](JUICESHOP/BUSINESS-LOGIC/README.md) | Investigate payment, quantity and registration decisions |
| [Java dependency vulnerability triage](JAVA-DEPENDENCIES/README.md) | Assess a saved report and compare a fresh dependency scan |
| [TLS analysis with session keys](WIRESHARK/TLS-SESSION-KEYS/README.md) | Compare encrypted metadata and authorized decrypted content |

## Preparation

Provision only the components needed for the chosen exercise. Missing optional files can be retrieved using the commands in that exercise. Examples use `main`; use a reviewed Git commit for repeatable lessons. Run guest commands on the indicated VM, not the Proxmox host. Review scripts and target only the private lab.

OT files are prepared on OT-SRV01 (LAN3) and AppSrv01 (LAN2), but exercise containers do not start automatically. See [OT Compose setup and existing-VM download instructions](../INSTALLFILES/DOCKERFILES/OT-LAB/README.md). Tank/cooling are synthetic simulators; OpenPLC requires a separate project.

## Evidence and curriculum

Use the **Main course (Hx)** and **Subject** filters in GuacVM for suggested
H3/H4/H5 placement. Exercises can have several English subject tags, each with
its own source goal numbers and a description of the partial training coverage.
The portal shows required knowledge, exercises to complete first, optional
preparation and suggested next exercises. Official objective text stays Danish.
See the [course tagging guide](../INSTALLFILES/docs/exercise-course-tags.md) for
the source and editing format.

Save configuration, timestamps, observations, captures and cleanup results.
Partial alignment is not full objective achievement. A supplied stack or
successful deployment does not prove a running sensor or a detection. Difficulty
and actual curriculum achievement require instructor assessment.

Exercises without a justified direct curriculum link are explicitly **Extra
exercises** with no forced Hx, subject or goal. Both types require progression
and a [Danish Notion counterpart](https://www.notion.so/434b5effe0a881318c5ff0c2666965a8).

## Maintain this library

Add an English `EXERCISES/<topic>/README.md` (nested subtopics are supported)
and publish the matching Danish Notion student page. Follow [AGENTS.md](AGENTS.md)
and complete metadata/progression before publication. Run `python EXERCISES/validate.py`.
The portal discovers content without frontend edits; see the
[authoring and sync guide](../INSTALLFILES/docs/exercises-portal.md).

## Sources and further development

The [IU coverage roadmap](../INSTALLFILES/docs/iu-exercise-coverage.md) tracks the
remaining source areas and the work needed to bring all course tasks into this
library over time. Publication of a guide and successful lab validation are
tracked separately.

Several concrete tasks are independently written adaptations inspired by [Alexandra Instituttet / IU-kursus](https://github.com/alexandrainst/IU-kursus); individual pages link to the relevant source. Older course UI paths, addresses and Wazuh4.x assumptions are not installation guarantees for this lab. Use the actual installed versions and prove collection/detection. Further IU tasks and links from future Notion H3/H4/H5 courses are roadmap work; no validated curriculum mapping is claimed.

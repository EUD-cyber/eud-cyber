# CyberLab exercises

This catalogue separates installed material, optional manual setup and planned
exercises. A deployed VM or a supplied Compose file does not prove that the
application, sensor or detection is running. Use the private lab targets and
record configuration, timestamps, observations and cleanup for each exercise.


## Find an exercise

In **Guacamole > Exercises**, use **Main course (Hx)** and **Subject** to find
exercises for your course, or search for a title, topic or learning objective.
For a guided route through an area, choose a [learning path](#learning-paths).
To choose one task directly, use the complete library below. Each link opens
that exercise's own README with preparation, tasks, evidence and cleanup.
Course/subject placement is attached to each exercise; choosing a path does
not replace it or mean that every task in the area is required for your course.

## Exercise library

Each exercise has its own folder and README. Open it for requirements, setup/download commands, tasks and cleanup. New README pages are automatically discovered by the GuacVM Exercises tab; the Git repository is the content source.

Focus describes the practical skill or investigation in each exercise. Main course
(Hx) and subject placement are separate metadata, available through the portal
filters; learning paths below suggest a progression through the same library.

| Exercise | Focus |
|---|---|
| [Juice Shop](JUICESHOP/README.md) | Investigate web vulnerabilities through controlled challenge requests |
| [WAF and DVWA](WEB-WAF-DVWA/README.md) | Compare normal and malicious requests through a web application firewall |
| [Kali password recovery](KALI-PASSWORD/README.md) | Recover a training archive password and verify the result |
| [Wireshark: offline and live](WIRESHARK/README.md) | Capture lab traffic and interpret protocols and TCP streams |
| [Wazuh SSH anomaly detection](WAZUH-SSH/README.md) | Compare SSH activity with anomaly findings and source logs |
| [Network segmentation](NETWORK/README.md) | Verify segmentation and allowed or rejected traffic across zones |
| [Suricata IDS](SURICATA/README.md) | Correlate controlled lab traffic with IDS alerts |
| [RADIUS and LDAP](RADIUS/README.md) | Test RADIUS authentication and diagnose LDAP or shared-secret failures |
| [IPS helper](IPS/README.md) | Verify whether an inline control blocks the selected lab traffic |
| [MrNobody scenarios](MRNOBODY/README.md) | Correlate a bounded attack scenario with endpoint and network evidence |
| [T-Pot telemetry](TPOT/README.md) | Compare controlled lab contacts with honeypot telemetry |
| [Optional GVM / OpenVAS](OPENVAS/README.md) | Assess vulnerability findings against the actual target and service |
| [Optional Windows ASR / WMI](ASR/README.md) | Test an optional Windows protection policy and verify its effect |
| [OT: water tank](OT-WATER-TANK/README.md) | Observe Modbus control changes and the simulated water-tank response |
| [OT: cooling loop](OT-COOLING/README.md) | Compare manual and automatic cooling control and alarms |
| [OT: visual HMI](OT-HMI/README.md) | Build a cross-zone FUXA HMI |
| [OT: MQTT telemetry](OT-MQTT/README.md) | Publish/subscribe across LAN2 and LAN3 |
| [OT: Node-RED flow](OT-NODERED/README.md) | Parse telemetry and route alarm messages |
| [OT: OpenPLC extension](OT-OPENPLC/README.md) | Supply and validate an Editor project |
| [Wazuh: trace the log chain](WAZUH-LOG-CHAIN/README.md) | Prove local events arrive before interpreting alerts |
| [Juice Shop: DevTools and web proxy](WEB-PROXY/README.md) | Inspect requests, sessions and scanner findings |
| [Container SBOM and vulnerability triage](SBOM/README.md) | Compare inventories and assess actual applicability |
| [Linux least privilege](LINUX-PRIVILEGES/README.md) | Validate narrow permissions and rejected actions |
| [OT: visual process and student-built detection](OT-VISUAL-PROCESS/README.md) | Observe operation, interruptions and build your own Wazuh detection |
| [PCAP: Plaintext authentication](WIRESHARK/PLAINTEXT/README.md) | Identify plaintext authentication evidence and its limits |
| [PCAP: Injection attempts](WIRESHARK/INJECTION/README.md) | Investigate injection attempts in recorded web traffic |
| [PCAP: Access control](WIRESHARK/ACCESS-CONTROL/README.md) | Assess access-control evidence in recorded requests and responses |
| [PCAP: Misconfiguration and probing](WIRESHARK/MISCONFIGURATION/README.md) | Investigate misconfiguration and probing in recorded traffic |
| [PCAP: Network scanning](WIRESHARK/SCANNING/README.md) | Identify network scanning patterns in a saved capture |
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
| [Apache TLS and mTLS: before and after client import](WIRESHARK/TLS-MTLS/README.md) | Compare encrypted handshakes and validate client identity before and after import |
| [Design and verify a small backup](BACKUP/PLAN/README.md) | Define backup scope, recovery targets and a verifiable backup plan |
| [Restore data and test the result](BACKUP/RESTORE/README.md) | Restore selected data and verify the recovered result |
| [Recovery plan and continuity tabletop](BACKUP/RECOVERY-PLAN/README.md) | Document recovery priorities and test a continuity plan |
| [Asset inventory and CIA impact](RISK/ASSETS-CIA/README.md) | Identify assets and assess confidentiality, integrity and availability |
| [Assess a risk and verify one hardening control](RISK/CIS-CONTROL/README.md) | Assess a risk and verify a selected hardening control |
| [Prioritise security improvements for management](RISK/PRIORITISATION/README.md) | Prioritise security improvements and explain their business value |
| [Network change with acceptance tests and rollback](NETWORK/CHANGE/README.md) | Apply a network change with acceptance checks and rollback |
| [Evidence-based network security audit](NETWORK/AUDIT/README.md) | Assess network security using configuration and traffic evidence |
| [Juice Shop: investigate SQL injection](WEB/SQLI/README.md) | Investigate SQL injection through requests and responses |
| [Juice Shop: input, output and browser execution](WEB/XSS/README.md) | Trace untrusted input into browser execution |
| [Juice Shop: session and token boundaries](WEB/SESSIONS/README.md) | Investigate session handling and token boundaries |
| [Scoped ZAP findings and WAF comparison](WEB/ZAP-WAF/README.md) | Compare scoped scanner findings with WAF behavior |
| [Security design and error-handling review](WEB/SECURE-DESIGN/README.md) | Review application security design and error handling |
| [Endpoint inventory and update baseline](ENDPOINT/INVENTORY/README.md) | Inventory endpoints and assess their update baseline |
| [Verify an endpoint policy with positive and negative tests](ENDPOINT/POLICY/README.md) | Verify an endpoint policy with accepted and rejected actions |
| [BYOD risk, compliance and staff guidance](ENDPOINT/BYOD/README.md) | Assess BYOD risks and write staff guidance |
| [Observe and report a known security event](INCIDENT/OBSERVATION/README.md) | Observe and report a known security event |
| [Investigate, contain and verify recovery](INCIDENT/INVESTIGATION/README.md) | Investigate an incident, contain it and verify recovery |
| [Escalation, specialist handover and lessons learned](INCIDENT/HANDOVER/README.md) | Prepare escalation, specialist handover and lessons learned |

## Learning paths

The library now contains 59 exercises. A learning path is a suggested sequence
of separate exercises in one area; the links below open the same exercise
folders as the complete library above. All current exercises appear in at least
one path. These are recommended routes, not mandatory bundles or completion records.

Read each exercise's CyberLab preparation and **Complete first** requirements.
Hard prerequisites take precedence over this overview and can belong to another
area. Optional services and hardware must be prepared explicitly.

| Path | Foundation | Applied work | Advanced work |
|---|---|---|---|
| Backup | [Plan](BACKUP/PLAN/README.md) | [Restore and verify](BACKUP/RESTORE/README.md) | [Recovery and continuity](BACKUP/RECOVERY-PLAN/README.md) |
| Risk | [Assets and CIA](RISK/ASSETS-CIA/README.md) | [Risk and CIS control](RISK/CIS-CONTROL/README.md) | [Prioritise improvements](RISK/PRIORITISATION/README.md) |
| Networks | [Segmentation](NETWORK/README.md) | [ARP](NETWORK/ARP/README.md)<br>[DNS and firewall](DNS-FILTERING/README.md)<br>[Publish a service](NETWORK/SERVICE-PUBLISHING/README.md)<br>[Change and rollback](NETWORK/CHANGE/README.md) | [Network audit](NETWORK/AUDIT/README.md) |
| Traffic analysis and TLS | [Wireshark introduction](WIRESHARK/README.md) | [Plaintext](WIRESHARK/PLAINTEXT/README.md)<br>[Scanning](WIRESHARK/SCANNING/README.md)<br>[Injection evidence](WIRESHARK/INJECTION/README.md)<br>[Access-control evidence](WIRESHARK/ACCESS-CONTROL/README.md)<br>[Misconfiguration](WIRESHARK/MISCONFIGURATION/README.md) | [TLS session secrets](WIRESHARK/TLS-SESSION-KEYS/README.md)<br>[Apache TLS and mTLS](WIRESHARK/TLS-MTLS/README.md) |
| Web security | [Juice Shop introduction](JUICESHOP/README.md)<br>[DevTools and proxy](WEB-PROXY/README.md)<br>[Sessions and tokens](WEB/SESSIONS/README.md) | [SQL injection](WEB/SQLI/README.md)<br>[Browser execution](WEB/XSS/README.md)<br>[Business logic](JUICESHOP/BUSINESS-LOGIC/README.md) | [WAF and DVWA](WEB-WAF-DVWA/README.md)<br>[ZAP and WAF comparison](WEB/ZAP-WAF/README.md)<br>[Security design review](WEB/SECURE-DESIGN/README.md) |
| Passwords and access | [Password recovery](KALI-PASSWORD/README.md) | [Least privilege](LINUX-PRIVILEGES/README.md)<br>[RADIUS and LDAP](RADIUS/README.md)<br>[User lifecycle](RADIUS/USER-LIFECYCLE/README.md) | [Authentication vs authorization](RADIUS/AUTHORIZATION/README.md) |
| Endpoints | [Inventory and updates](ENDPOINT/INVENTORY/README.md) | [Policy verification](ENDPOINT/POLICY/README.md)<br>[Optional Windows ASR](ASR/README.md) | [BYOD risk and guidance](ENDPOINT/BYOD/README.md) |
| Detection and incident response | [Verify the log chain](WAZUH-LOG-CHAIN/README.md)<br>[Suricata IDS](SURICATA/README.md)<br>[Observe and report](INCIDENT/OBSERVATION/README.md) | [SSH anomalies](WAZUH-SSH/README.md)<br>[File integrity](WAZUH-FIM/README.md)<br>[Inline blocking](IPS/README.md)<br>[Honeypot telemetry](TPOT/README.md)<br>[Bounded scenarios](MRNOBODY/README.md)<br>[Investigate and contain](INCIDENT/INVESTIGATION/README.md) | [Correlate a timeline](INCIDENT-TIMELINE/README.md)<br>[Escalation and handover](INCIDENT/HANDOVER/README.md) |
| Vulnerability assessment | [Inventory and SBOM](SBOM/README.md) | [Dependency triage](JAVA-DEPENDENCIES/README.md) | [Optional GVM assessment](OPENVAS/README.md) |
| OT and telemetry | [Water tank](OT-WATER-TANK/README.md)<br>[Cooling control](OT-COOLING/README.md)<br>[MQTT telemetry](OT-MQTT/README.md) | [Visual HMI](OT-HMI/README.md)<br>[Node-RED](OT-NODERED/README.md) | [Optional OpenPLC project](OT-OPENPLC/README.md)<br>[Visual process and detection](OT-VISUAL-PROCESS/README.md) |

Foundation/applied/advanced describe the suggested learning sequence, not H3/H4/H5
placement or difficulty certification. Use the actual course/subject filters for
curriculum alignment. Completing a path does not certify full goal achievement.

New and revised exercises must be reviewed against these paths and their own
progression links. The publication validator rejects missing membership or broken
links; deliberately standalone exercises require an explicit metadata reason.
Maintainers must follow [the publication rules](AGENTS.md).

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

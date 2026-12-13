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

Each exercise starts preparation with short **Lab requirements** listing the
VMs/services and manual additions needed. Optional components are labelled;
OVS and SONiC are alternatives where stated. **Windows is not installed by
default:** install a compatible Windows client/server VM in the lab before any
Windows exercise, or reuse the VM installed for its prerequisite. Detailed
setup and readiness checks follow below the short requirements.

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
| [Cloud security: responsibility and evidence](CLOUD/SHARED-RESPONSIBILITY/README.md) | Compare control ownership and available security evidence across IaaS, PaaS and SaaS. |
| [Record a risk, control and evidence in a GRC tool](GRC/RISK-REGISTER/README.md) | Use CISO Assistant to link an asset, risk scenario, applied control and review evidence. |
| [Replace repeated permission fixes with a preventive export control](DEFENCE/PROACTIVE-CONTROL/README.md) | Measure a recurring permission error, implement a preventive creation step and verify its limits. |
| [Find successful and failed Windows logons](WINDOWS/LOGIN-EVENTS/README.md) | Generate a small controlled login baseline and analyse Security events by named XML fields. |
| [Trace a simulated session with RADIUS accounting](RADIUS/ACCOUNTING/README.md) | Send real Start, Interim-Update and Stop packets and distinguish accounting from authentication. |
| [Does an old token survive a password change?](WEB/TOKEN-REVOCATION/README.md) | Replay one owned authenticated request before and after password change, and verify identity rather than HTTP status alone. |
| [Assess a data breach and rehearse the response](DATA/BREACH-CASE/README.md) | Analyse a fictional export exposure, assess applicable obligations and rehearse containment and communication decisions. |
| [Trace Windows logons from the endpoint to Wazuh](WINDOWS/WAZUH-LOGIN/README.md) | Correlate local Windows Security records with actual Wazuh documents and diagnose collection gaps. |

## Learning paths

Choose one of the nine subject areas below. Each path suggests a progression
through separate exercises, and every exercise keeps its own folder, preparation,
tasks, evidence and cleanup. The 67 current exercises all appear in at least one
path. Some appear in several areas because the same practical task trains more
than one skill. These are recommended routes, not mandatory bundles or completion
records. The [Danish learning-path overview in Notion](https://www.notion.so/435b5effe0a881ac8629cffc63710562)
provides access to the Danish material.

### Subject areas and focus

| Learning path | What you practise |
|---|---|
| Networks and network security | Understand traffic, verify segmentation and firewall policy, inspect packets, compare TLS/mTLS, and validate changes. |
| Offensive security | Investigate authorised lab targets, recognise scanning, test selected weaknesses, and document evidence and limits. |
| Web and application security | Inspect HTTP, test input/session/role boundaries, assess dependencies, and compare application behaviour with WAF findings. |
| Defensive security and hardening | Establish endpoint baselines, apply least privilege and protection policies, and verify that controls actually work. |
| Log analysis, detection and incident response | Prove log collection, analyse endpoint/network evidence, test detections, and investigate, contain and hand over incidents. |
| Identity and access management | Manage identities, distinguish authentication from authorisation, test permissions, and verify certificate-based client identity. |
| Data security and recovery | Identify exposed data, use encrypted transport, plan backups, verify restoration, and rehearse recovery priorities. |
| GRC, risk and security management | Assess assets and risks, verify controls, prioritise improvements, and document policies, changes and continuity decisions. |
| OT and IoT security | Observe simulated industrial processes and telemetry, build HMI/automation flows, and detect controlled process changes. |

The focus describes the direction of each path, not a claim that the current
exercises cover every topic in the area. OT work currently uses simulated
processes; it is not a complete IoT-device-management course. GRC includes risk, a practical GRC-tool task and a fictional breach case;
these tasks do not cover every framework or certify compliance.

### Suggested progression

Read each exercise's CyberLab preparation and **Complete first** requirements.
Hard prerequisites take precedence over this overview and can belong to another
area. Optional services and hardware must be prepared explicitly.

| Path | Foundation | Applied work | Advanced work |
|---|---|---|---|
| Networks and network security | [Segmentation](NETWORK/README.md)<br>[Wireshark introduction](WIRESHARK/README.md) | [ARP](NETWORK/ARP/README.md)<br>[DNS and firewall](DNS-FILTERING/README.md)<br>[Publish a service](NETWORK/SERVICE-PUBLISHING/README.md)<br>[TLS session secrets](WIRESHARK/TLS-SESSION-KEYS/README.md)<br>[Apache TLS and mTLS](WIRESHARK/TLS-MTLS/README.md) | [Change and rollback](NETWORK/CHANGE/README.md)<br>[Network audit](NETWORK/AUDIT/README.md) |
| Offensive security | [Juice Shop introduction](JUICESHOP/README.md)<br>[DevTools and proxy](WEB-PROXY/README.md)<br>[Password recovery](KALI-PASSWORD/README.md) | [Scanning evidence in a PCAP](WIRESHARK/SCANNING/README.md)<br>[SQL injection](WEB/SQLI/README.md)<br>[Browser execution](WEB/XSS/README.md)<br>[Business logic](JUICESHOP/BUSINESS-LOGIC/README.md) | [Optional GVM assessment](OPENVAS/README.md)<br>[Bounded attack and evidence scenarios](MRNOBODY/README.md) |
| Web and application security | [Juice Shop introduction](JUICESHOP/README.md)<br>[DevTools and proxy](WEB-PROXY/README.md)<br>[Sessions and tokens](WEB/SESSIONS/README.md) | [SQL injection](WEB/SQLI/README.md)<br>[Browser execution](WEB/XSS/README.md)<br>[Business logic](JUICESHOP/BUSINESS-LOGIC/README.md)<br>[WAF and DVWA](WEB-WAF-DVWA/README.md)<br>[Does an old token survive a password change?](WEB/TOKEN-REVOCATION/README.md) | [ZAP and WAF comparison](WEB/ZAP-WAF/README.md)<br>[Container SBOM](SBOM/README.md)<br>[Java dependency triage](JAVA-DEPENDENCIES/README.md)<br>[Security design review](WEB/SECURE-DESIGN/README.md) |
| Defensive security and hardening | [Endpoint inventory and updates](ENDPOINT/INVENTORY/README.md)<br>[Least privilege](LINUX-PRIVILEGES/README.md)<br>[Segmentation](NETWORK/README.md)<br>[Cloud security: responsibility and evidence](CLOUD/SHARED-RESPONSIBILITY/README.md) | [Endpoint policy verification](ENDPOINT/POLICY/README.md)<br>[Optional Windows ASR](ASR/README.md)<br>[DNS and firewall](DNS-FILTERING/README.md)<br>[Container SBOM](SBOM/README.md)<br>[Java dependency triage](JAVA-DEPENDENCIES/README.md)<br>[Replace repeated permission fixes with a preventive export control](DEFENCE/PROACTIVE-CONTROL/README.md)<br>[Trace Windows logons from the endpoint to Wazuh](WINDOWS/WAZUH-LOGIN/README.md) | [Inline blocking](IPS/README.md)<br>[Change and rollback](NETWORK/CHANGE/README.md)<br>[Network audit](NETWORK/AUDIT/README.md)<br>[BYOD risk and guidance](ENDPOINT/BYOD/README.md) |
| Log analysis, detection and incident response | [Wireshark introduction](WIRESHARK/README.md)<br>[Verify the log chain](WAZUH-LOG-CHAIN/README.md)<br>[Observe and report](INCIDENT/OBSERVATION/README.md)<br>[Find successful and failed Windows logons](WINDOWS/LOGIN-EVENTS/README.md) | [Plaintext evidence](WIRESHARK/PLAINTEXT/README.md)<br>[Scanning evidence](WIRESHARK/SCANNING/README.md)<br>[Injection evidence](WIRESHARK/INJECTION/README.md)<br>[Access-control evidence](WIRESHARK/ACCESS-CONTROL/README.md)<br>[Misconfiguration evidence](WIRESHARK/MISCONFIGURATION/README.md)<br>[Suricata IDS](SURICATA/README.md)<br>[SSH anomalies](WAZUH-SSH/README.md)<br>[File integrity](WAZUH-FIM/README.md)<br>[Honeypot telemetry](TPOT/README.md)<br>[Trace a simulated session with RADIUS accounting](RADIUS/ACCOUNTING/README.md)<br>[Trace Windows logons from the endpoint to Wazuh](WINDOWS/WAZUH-LOGIN/README.md) | [Bounded scenarios](MRNOBODY/README.md)<br>[Correlate a timeline](INCIDENT-TIMELINE/README.md)<br>[Investigate and contain](INCIDENT/INVESTIGATION/README.md)<br>[Escalation and handover](INCIDENT/HANDOVER/README.md)<br>[Assess a data breach and rehearse the response](DATA/BREACH-CASE/README.md) |
| Identity and access management | [RADIUS and LDAP](RADIUS/README.md)<br>[Least privilege](LINUX-PRIVILEGES/README.md) | [User lifecycle](RADIUS/USER-LIFECYCLE/README.md)<br>[Authentication vs authorization](RADIUS/AUTHORIZATION/README.md)<br>[Trace a simulated session with RADIUS accounting](RADIUS/ACCOUNTING/README.md)<br>[Does an old token survive a password change?](WEB/TOKEN-REVOCATION/README.md) | [Apache TLS and mTLS](WIRESHARK/TLS-MTLS/README.md)<br>[Sessions and tokens](WEB/SESSIONS/README.md) |
| Data security and recovery | [Backup plan](BACKUP/PLAN/README.md)<br>[Assets and CIA](RISK/ASSETS-CIA/README.md) | [Restore and verify](BACKUP/RESTORE/README.md)<br>[Plaintext exposure](WIRESHARK/PLAINTEXT/README.md)<br>[TLS session secrets](WIRESHARK/TLS-SESSION-KEYS/README.md)<br>[Apache TLS and mTLS](WIRESHARK/TLS-MTLS/README.md) | [Recovery and continuity](BACKUP/RECOVERY-PLAN/README.md)<br>[Assess a data breach and rehearse the response](DATA/BREACH-CASE/README.md) |
| GRC, risk and security management | [Assets and CIA](RISK/ASSETS-CIA/README.md)<br>[Cloud security: responsibility and evidence](CLOUD/SHARED-RESPONSIBILITY/README.md) | [Risk and CIS control](RISK/CIS-CONTROL/README.md)<br>[Prioritise improvements](RISK/PRIORITISATION/README.md)<br>[BYOD risk and guidance](ENDPOINT/BYOD/README.md)<br>[Record a risk, control and evidence in a GRC tool](GRC/RISK-REGISTER/README.md)<br>[Replace repeated permission fixes with a preventive export control](DEFENCE/PROACTIVE-CONTROL/README.md) | [Change and rollback](NETWORK/CHANGE/README.md)<br>[Network audit](NETWORK/AUDIT/README.md)<br>[Recovery and continuity](BACKUP/RECOVERY-PLAN/README.md)<br>[Escalation and lessons learned](INCIDENT/HANDOVER/README.md)<br>[Assess a data breach and rehearse the response](DATA/BREACH-CASE/README.md) |
| OT and IoT security | [Water tank](OT-WATER-TANK/README.md)<br>[Cooling control](OT-COOLING/README.md)<br>[MQTT telemetry](OT-MQTT/README.md) | [Visual HMI](OT-HMI/README.md)<br>[Node-RED](OT-NODERED/README.md) | [Optional OpenPLC project](OT-OPENPLC/README.md)<br>[Visual process and detection](OT-VISUAL-PROCESS/README.md) |

Foundation/applied/advanced describe the suggested learning sequence, not H3/H4/H5
placement or difficulty certification. Use the actual course/subject filters for
curriculum alignment. Completing a path does not certify full goal achievement.

Choose an individual exercise when you already have its prerequisites. New
exercises should remain small and independently selectable, ranging from simple
observations to more demanding investigations. Difficulty belongs to the task,
not automatically to its position in a path or its Hx placement.

An exercise needs a justified direct subject/goal link to be a curriculum task.
Otherwise it belongs under **Extra exercises**, with a reason and a relevant path.
Path membership alone never creates a curriculum claim. Theory/wiki links can
be added later; the current exercises must explain what is needed to start.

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

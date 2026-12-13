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

## Exercise codes

Use the same code in Git, Guacamole and Danish Notion, for example
**APPSEC-002.03**: APPSEC is the primary subject area, 002 is the permanent
exercise number within that area (001–999), and .03 is the suggested difficulty.
One exercise keeps one code even when it belongs to several learning paths.

Difficulty: **01 Easy · 02 Easy / medium · 03 Medium · 04 Medium / hard · 05 Hard**.
The area prefixes are APPSEC, NETSEC, OFFSEC, DEFSEC, LOG, IAM, DATA, GRC and OT.
These are learning-area labels, independent of Hx and official subject/goal tags.
Search the code in Guacamole or the Notion Opgavekode column. Difficulty is an
instructional estimate, not a curriculum level or instructor verification.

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

| Code | Exercise | Focus |
|---|---|---|
| APPSEC-001.01 | [Juice Shop](PATH/APPSEC/APPSEC-001.01/README.md) | Investigate web vulnerabilities through controlled challenge requests |
| APPSEC-002.03 | [WAF and DVWA](PATH/APPSEC/APPSEC-002.03/README.md) | Compare normal and malicious requests through a web application firewall |
| OFFSEC-001.02 | [Kali password recovery](PATH/OFFSEC/OFFSEC-001.02/README.md) | Recover a training archive password and verify the result |
| NETSEC-001.01 | [Wireshark: offline and live](PATH/NETSEC/NETSEC-001.01/README.md) | Capture lab traffic and interpret protocols and TCP streams |
| LOG-001.05 | [Wazuh SSH anomaly detection](PATH/LOG/LOG-001.05/README.md) | Compare SSH activity with anomaly findings and source logs |
| NETSEC-002.02 | [Network segmentation](PATH/NETSEC/NETSEC-002.02/README.md) | Verify segmentation and allowed or rejected traffic across zones |
| LOG-002.03 | [Suricata IDS](PATH/LOG/LOG-002.03/README.md) | Correlate controlled lab traffic with IDS alerts |
| IAM-001.03 | [RADIUS and LDAP](PATH/IAM/IAM-001.03/README.md) | Test RADIUS authentication and diagnose LDAP or shared-secret failures |
| DEFSEC-001.04 | [IPS helper](PATH/DEFSEC/DEFSEC-001.04/README.md) | Verify whether an inline control blocks the selected lab traffic |
| OFFSEC-002.04 | [MrNobody scenarios](PATH/OFFSEC/OFFSEC-002.04/README.md) | Correlate a bounded attack scenario with endpoint and network evidence |
| LOG-003.03 | [T-Pot telemetry](PATH/LOG/LOG-003.03/README.md) | Compare controlled lab contacts with honeypot telemetry |
| OFFSEC-003.04 | [Optional GVM / OpenVAS](PATH/OFFSEC/OFFSEC-003.04/README.md) | Assess vulnerability findings against the actual target and service |
| DEFSEC-002.04 | [Optional Windows ASR / WMI](PATH/DEFSEC/DEFSEC-002.04/README.md) | Test an optional Windows protection policy and verify its effect |
| OT-001.02 | [OT: water tank](PATH/OT/OT-001.02/README.md) | Observe Modbus control changes and the simulated water-tank response |
| OT-002.03 | [OT: cooling loop](PATH/OT/OT-002.03/README.md) | Compare manual and automatic cooling control and alarms |
| OT-003.03 | [OT: visual HMI](PATH/OT/OT-003.03/README.md) | Build a cross-zone FUXA HMI |
| OT-004.03 | [OT: MQTT telemetry](PATH/OT/OT-004.03/README.md) | Publish/subscribe across LAN2 and LAN3 |
| OT-005.04 | [OT: Node-RED flow](PATH/OT/OT-005.04/README.md) | Parse telemetry and route alarm messages |
| OT-006.05 | [OT: OpenPLC extension](PATH/OT/OT-006.05/README.md) | Supply and validate an Editor project |
| LOG-004.02 | [Wazuh: trace the log chain](PATH/LOG/LOG-004.02/README.md) | Prove local events arrive before interpreting alerts |
| APPSEC-003.02 | [Juice Shop: DevTools and web proxy](PATH/APPSEC/APPSEC-003.02/README.md) | Inspect requests, sessions and scanner findings |
| APPSEC-004.03 | [Container SBOM and vulnerability triage](PATH/APPSEC/APPSEC-004.03/README.md) | Compare inventories and assess actual applicability |
| DEFSEC-003.02 | [Linux least privilege](PATH/DEFSEC/DEFSEC-003.02/README.md) | Validate narrow permissions and rejected actions |
| OT-007.05 | [OT: visual process and student-built detection](PATH/OT/OT-007.05/README.md) | Observe operation, interruptions and build your own Wazuh detection |
| LOG-005.01 | [PCAP: Plaintext authentication](PATH/LOG/LOG-005.01/README.md) | Identify plaintext authentication evidence and its limits |
| LOG-006.02 | [PCAP: Injection attempts](PATH/LOG/LOG-006.02/README.md) | Investigate injection attempts in recorded web traffic |
| LOG-007.04 | [PCAP: Access control](PATH/LOG/LOG-007.04/README.md) | Assess access-control evidence in recorded requests and responses |
| LOG-008.02 | [PCAP: Misconfiguration and probing](PATH/LOG/LOG-008.02/README.md) | Investigate misconfiguration and probing in recorded traffic |
| LOG-009.02 | [PCAP: Network scanning](PATH/LOG/LOG-009.02/README.md) | Identify network scanning patterns in a saved capture |
| LOG-010.04 | [Wazuh file integrity monitoring](PATH/LOG/LOG-010.04/README.md) | Trace file changes and build a narrowly scoped detection |
| LOG-011.04 | [Correlate a lab incident timeline](PATH/LOG/LOG-011.04/README.md) | Connect scanning, web, SSH and sudo evidence across sensors |
| NETSEC-003.03 | [DNS filtering and firewall policy](PATH/NETSEC/NETSEC-003.03/README.md) | Compare name resolution with connection enforcement |
| NETSEC-004.03 | [ARP observation and controlled manipulation](PATH/NETSEC/NETSEC-004.03/README.md) | Observe neighbor changes and validate a limited mitigation |
| NETSEC-005.03 | [Publish a service with a zone policy](PATH/NETSEC/NETSEC-005.03/README.md) | Validate NAT and a least-access traffic matrix |
| IAM-002.03 | [LDAP user lifecycle through RADIUS](PATH/IAM/IAM-002.03/README.md) | Create, test and disable an exercise identity |
| IAM-003.04 | [Authentication versus authorization](PATH/IAM/IAM-003.04/README.md) | Prove which operations an authenticated identity may perform |
| APPSEC-005.04 | [Juice Shop business logic and role enforcement](PATH/APPSEC/APPSEC-005.04/README.md) | Investigate payment, quantity and registration decisions |
| APPSEC-006.03 | [Java dependency vulnerability triage](PATH/APPSEC/APPSEC-006.03/README.md) | Assess a saved report and compare a fresh dependency scan |
| NETSEC-006.04 | [TLS analysis with session keys](PATH/NETSEC/NETSEC-006.04/README.md) | Compare encrypted metadata and authorized decrypted content |
| NETSEC-009.03 | [Apache TLS and mTLS: before and after client import](PATH/NETSEC/NETSEC-009.03/README.md) | Compare encrypted handshakes and validate client identity before and after import |
| DATA-001.02 | [Design and verify a small backup](PATH/DATA/DATA-001.02/README.md) | Define backup scope, recovery targets and a verifiable backup plan |
| DATA-002.03 | [Restore data and test the result](PATH/DATA/DATA-002.03/README.md) | Restore selected data and verify the recovered result |
| DATA-003.04 | [Recovery plan and continuity tabletop](PATH/DATA/DATA-003.04/README.md) | Document recovery priorities and test a continuity plan |
| GRC-001.01 | [Asset inventory and CIA impact](PATH/GRC/GRC-001.01/README.md) | Identify assets and assess confidentiality, integrity and availability |
| GRC-002.03 | [Assess a risk and verify one hardening control](PATH/GRC/GRC-002.03/README.md) | Assess a risk and verify a selected hardening control |
| GRC-003.04 | [Prioritise security improvements for management](PATH/GRC/GRC-003.04/README.md) | Prioritise security improvements and explain their business value |
| NETSEC-007.03 | [Network change with acceptance tests and rollback](PATH/NETSEC/NETSEC-007.03/README.md) | Apply a network change with acceptance checks and rollback |
| NETSEC-008.04 | [Evidence-based network security audit](PATH/NETSEC/NETSEC-008.04/README.md) | Assess network security using configuration and traffic evidence |
| APPSEC-007.03 | [Juice Shop: investigate SQL injection](PATH/APPSEC/APPSEC-007.03/README.md) | Investigate SQL injection through requests and responses |
| APPSEC-008.03 | [Juice Shop: input, output and browser execution](PATH/APPSEC/APPSEC-008.03/README.md) | Trace untrusted input into browser execution |
| APPSEC-009.03 | [Juice Shop: session and token boundaries](PATH/APPSEC/APPSEC-009.03/README.md) | Investigate session handling and token boundaries |
| APPSEC-010.04 | [Scoped ZAP findings and WAF comparison](PATH/APPSEC/APPSEC-010.04/README.md) | Compare scoped scanner findings with WAF behavior |
| APPSEC-011.05 | [Security design and error-handling review](PATH/APPSEC/APPSEC-011.05/README.md) | Review application security design and error handling |
| DEFSEC-004.01 | [Endpoint inventory and update baseline](PATH/DEFSEC/DEFSEC-004.01/README.md) | Inventory endpoints and assess their update baseline |
| DEFSEC-005.03 | [Verify an endpoint policy with positive and negative tests](PATH/DEFSEC/DEFSEC-005.03/README.md) | Verify an endpoint policy with accepted and rejected actions |
| DEFSEC-006.03 | [BYOD risk, compliance and staff guidance](PATH/DEFSEC/DEFSEC-006.03/README.md) | Assess BYOD risks and write staff guidance |
| LOG-012.02 | [Observe and report a known security event](PATH/LOG/LOG-012.02/README.md) | Observe and report a known security event |
| LOG-013.04 | [Investigate, contain and verify recovery](PATH/LOG/LOG-013.04/README.md) | Investigate an incident, contain it and verify recovery |
| LOG-014.05 | [Escalation, specialist handover and lessons learned](PATH/LOG/LOG-014.05/README.md) | Prepare escalation, specialist handover and lessons learned |
| GRC-004.01 | [Cloud security: responsibility and evidence](PATH/GRC/GRC-004.01/README.md) | Compare control ownership and available security evidence across IaaS, PaaS and SaaS. |
| GRC-005.03 | [Record a risk, control and evidence in a GRC tool](PATH/GRC/GRC-005.03/README.md) | Use CISO Assistant to link an asset, risk scenario, applied control and review evidence. |
| DEFSEC-007.03 | [Replace repeated permission fixes with a preventive export control](PATH/DEFSEC/DEFSEC-007.03/README.md) | Measure a recurring permission error, implement a preventive creation step and verify its limits. |
| LOG-015.01 | [Find successful and failed Windows logons](PATH/LOG/LOG-015.01/README.md) | Generate a small controlled login baseline and analyse Security events by named XML fields. |
| IAM-004.03 | [Trace a simulated session with RADIUS accounting](PATH/IAM/IAM-004.03/README.md) | Send real Start, Interim-Update and Stop packets and distinguish accounting from authentication. |
| APPSEC-012.03 | [Does an old token survive a password change?](PATH/APPSEC/APPSEC-012.03/README.md) | Replay one owned authenticated request before and after password change, and verify identity rather than HTTP status alone. |
| DATA-004.05 | [Assess a data breach and rehearse the response](PATH/DATA/DATA-004.05/README.md) | Analyse a fictional export exposure, assess applicable obligations and rehearse containment and communication decisions. |
| LOG-016.03 | [Trace Windows logons from the endpoint to Wazuh](PATH/LOG/LOG-016.03/README.md) | Correlate local Windows Security records with actual Wazuh documents and diagnose collection gaps. |
| NETSEC-010.02 | [OSPF: from Hello to adjacency](PATH/NETSEC/NETSEC-010.02/README.md) | Separate OSPF from normal traffic and reconstruct neighbor discovery and database exchange. |
| NETSEC-011.03 | [OSPF: audit MD5 authentication](PATH/NETSEC/NETSEC-011.03/README.md) | Compare unauthenticated, accepted MD5 and rejected MD5 exchanges; report authentication limits. |
| NETSEC-012.03 | [OSPF: diagnose area, mask and subnet faults](PATH/NETSEC/NETSEC-012.03/README.md) | Diagnose three failed adjacencies from packet evidence and propose one change per fault. |
| NETSEC-013.04 | [OSPF: trace LSA types 1–5 across areas](PATH/NETSEC/NETSEC-013.04/README.md) | Associate each LSA with its origin, area scope and purpose using two capture points. |
| NETSEC-014.05 | [OSPF: compare stub, NSSA and totally NSSA](PATH/NETSEC/NETSEC-014.05/README.md) | Compare normal, stub, totally stub, NSSA and totally NSSA; trace Type 7 to Type 5. |

## Learning paths

Browse the [path folders and plans](PATH/index.md). Each path has an `index.md`,
a `plan.md`, and its primary exercises in permanent code folders. Shared tasks
link to their canonical folder rather than duplicating content.

Choose one of the nine subject areas below. Each path suggests a progression
through separate exercises, and every exercise keeps its own folder, preparation,
tasks, evidence and cleanup. The 72 current exercises all appear in at least one
path. Some appear in several areas because the same practical task trains more
than one skill. These are recommended routes, not mandatory bundles or completion
records. The [Danish learning-path overview in Notion](https://www.notion.so/435b5effe0a881ac8629cffc63710562)
provides access to the Danish material.

### Subject areas and focus

| Learning path | What you practise |
|---|---|
| Networks and network security | Understand traffic, verify segmentation and firewall policy, inspect packets and OSPF adjacency/LSAs, compare TLS/mTLS, and validate changes. |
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
| Networks and network security | NETSEC-002.02 [Segmentation](PATH/NETSEC/NETSEC-002.02/README.md)<br>NETSEC-001.01 [Wireshark introduction](PATH/NETSEC/NETSEC-001.01/README.md) <br>NETSEC-010.02 [OSPF Hello and adjacency](PATH/NETSEC/NETSEC-010.02/README.md) | NETSEC-004.03 [ARP](PATH/NETSEC/NETSEC-004.03/README.md)<br>NETSEC-003.03 [DNS and firewall](PATH/NETSEC/NETSEC-003.03/README.md)<br>NETSEC-005.03 [Publish a service](PATH/NETSEC/NETSEC-005.03/README.md)<br>NETSEC-006.04 [TLS session secrets](PATH/NETSEC/NETSEC-006.04/README.md)<br>NETSEC-009.03 [Apache TLS and mTLS](PATH/NETSEC/NETSEC-009.03/README.md) <br>NETSEC-011.03 [OSPF MD5 audit](PATH/NETSEC/NETSEC-011.03/README.md)<br>NETSEC-012.03 [OSPF adjacency faults](PATH/NETSEC/NETSEC-012.03/README.md) | NETSEC-007.03 [Change and rollback](PATH/NETSEC/NETSEC-007.03/README.md)<br>NETSEC-008.04 [Network audit](PATH/NETSEC/NETSEC-008.04/README.md) <br>NETSEC-013.04 [OSPF LSA types 1–5](PATH/NETSEC/NETSEC-013.04/README.md)<br>NETSEC-014.05 [OSPF area comparison — extra](PATH/NETSEC/NETSEC-014.05/README.md) |
| Offensive security | APPSEC-001.01 [Juice Shop introduction](PATH/APPSEC/APPSEC-001.01/README.md)<br>APPSEC-003.02 [DevTools and proxy](PATH/APPSEC/APPSEC-003.02/README.md)<br>OFFSEC-001.02 [Password recovery](PATH/OFFSEC/OFFSEC-001.02/README.md) | LOG-009.02 [Scanning evidence in a PCAP](PATH/LOG/LOG-009.02/README.md)<br>APPSEC-007.03 [SQL injection](PATH/APPSEC/APPSEC-007.03/README.md)<br>APPSEC-008.03 [Browser execution](PATH/APPSEC/APPSEC-008.03/README.md)<br>APPSEC-005.04 [Business logic](PATH/APPSEC/APPSEC-005.04/README.md) | OFFSEC-003.04 [Optional GVM assessment](PATH/OFFSEC/OFFSEC-003.04/README.md)<br>OFFSEC-002.04 [Bounded attack and evidence scenarios](PATH/OFFSEC/OFFSEC-002.04/README.md) |
| Web and application security | APPSEC-001.01 [Juice Shop introduction](PATH/APPSEC/APPSEC-001.01/README.md)<br>APPSEC-003.02 [DevTools and proxy](PATH/APPSEC/APPSEC-003.02/README.md)<br>APPSEC-009.03 [Sessions and tokens](PATH/APPSEC/APPSEC-009.03/README.md) | APPSEC-007.03 [SQL injection](PATH/APPSEC/APPSEC-007.03/README.md)<br>APPSEC-008.03 [Browser execution](PATH/APPSEC/APPSEC-008.03/README.md)<br>APPSEC-005.04 [Business logic](PATH/APPSEC/APPSEC-005.04/README.md)<br>APPSEC-002.03 [WAF and DVWA](PATH/APPSEC/APPSEC-002.03/README.md)<br>APPSEC-012.03 [Does an old token survive a password change?](PATH/APPSEC/APPSEC-012.03/README.md) | APPSEC-010.04 [ZAP and WAF comparison](PATH/APPSEC/APPSEC-010.04/README.md)<br>APPSEC-004.03 [Container SBOM](PATH/APPSEC/APPSEC-004.03/README.md)<br>APPSEC-006.03 [Java dependency triage](PATH/APPSEC/APPSEC-006.03/README.md)<br>APPSEC-011.05 [Security design review](PATH/APPSEC/APPSEC-011.05/README.md) |
| Defensive security and hardening | DEFSEC-004.01 [Endpoint inventory and updates](PATH/DEFSEC/DEFSEC-004.01/README.md)<br>DEFSEC-003.02 [Least privilege](PATH/DEFSEC/DEFSEC-003.02/README.md)<br>NETSEC-002.02 [Segmentation](PATH/NETSEC/NETSEC-002.02/README.md)<br>GRC-004.01 [Cloud security: responsibility and evidence](PATH/GRC/GRC-004.01/README.md) | DEFSEC-005.03 [Endpoint policy verification](PATH/DEFSEC/DEFSEC-005.03/README.md)<br>DEFSEC-002.04 [Optional Windows ASR](PATH/DEFSEC/DEFSEC-002.04/README.md)<br>NETSEC-003.03 [DNS and firewall](PATH/NETSEC/NETSEC-003.03/README.md)<br>APPSEC-004.03 [Container SBOM](PATH/APPSEC/APPSEC-004.03/README.md)<br>APPSEC-006.03 [Java dependency triage](PATH/APPSEC/APPSEC-006.03/README.md)<br>DEFSEC-007.03 [Replace repeated permission fixes with a preventive export control](PATH/DEFSEC/DEFSEC-007.03/README.md)<br>LOG-016.03 [Trace Windows logons from the endpoint to Wazuh](PATH/LOG/LOG-016.03/README.md) | DEFSEC-001.04 [Inline blocking](PATH/DEFSEC/DEFSEC-001.04/README.md)<br>NETSEC-007.03 [Change and rollback](PATH/NETSEC/NETSEC-007.03/README.md)<br>NETSEC-008.04 [Network audit](PATH/NETSEC/NETSEC-008.04/README.md)<br>DEFSEC-006.03 [BYOD risk and guidance](PATH/DEFSEC/DEFSEC-006.03/README.md) |
| Log analysis, detection and incident response | NETSEC-001.01 [Wireshark introduction](PATH/NETSEC/NETSEC-001.01/README.md)<br>LOG-004.02 [Verify the log chain](PATH/LOG/LOG-004.02/README.md)<br>LOG-012.02 [Observe and report](PATH/LOG/LOG-012.02/README.md)<br>LOG-015.01 [Find successful and failed Windows logons](PATH/LOG/LOG-015.01/README.md) | LOG-005.01 [Plaintext evidence](PATH/LOG/LOG-005.01/README.md)<br>LOG-009.02 [Scanning evidence](PATH/LOG/LOG-009.02/README.md)<br>LOG-006.02 [Injection evidence](PATH/LOG/LOG-006.02/README.md)<br>LOG-007.04 [Access-control evidence](PATH/LOG/LOG-007.04/README.md)<br>LOG-008.02 [Misconfiguration evidence](PATH/LOG/LOG-008.02/README.md)<br>LOG-002.03 [Suricata IDS](PATH/LOG/LOG-002.03/README.md)<br>LOG-001.05 [SSH anomalies](PATH/LOG/LOG-001.05/README.md)<br>LOG-010.04 [File integrity](PATH/LOG/LOG-010.04/README.md)<br>LOG-003.03 [Honeypot telemetry](PATH/LOG/LOG-003.03/README.md)<br>IAM-004.03 [Trace a simulated session with RADIUS accounting](PATH/IAM/IAM-004.03/README.md)<br>LOG-016.03 [Trace Windows logons from the endpoint to Wazuh](PATH/LOG/LOG-016.03/README.md) | OFFSEC-002.04 [Bounded scenarios](PATH/OFFSEC/OFFSEC-002.04/README.md)<br>LOG-011.04 [Correlate a timeline](PATH/LOG/LOG-011.04/README.md)<br>LOG-013.04 [Investigate and contain](PATH/LOG/LOG-013.04/README.md)<br>LOG-014.05 [Escalation and handover](PATH/LOG/LOG-014.05/README.md)<br>DATA-004.05 [Assess a data breach and rehearse the response](PATH/DATA/DATA-004.05/README.md) |
| Identity and access management | IAM-001.03 [RADIUS and LDAP](PATH/IAM/IAM-001.03/README.md)<br>DEFSEC-003.02 [Least privilege](PATH/DEFSEC/DEFSEC-003.02/README.md) | IAM-002.03 [User lifecycle](PATH/IAM/IAM-002.03/README.md)<br>IAM-003.04 [Authentication vs authorization](PATH/IAM/IAM-003.04/README.md)<br>IAM-004.03 [Trace a simulated session with RADIUS accounting](PATH/IAM/IAM-004.03/README.md)<br>APPSEC-012.03 [Does an old token survive a password change?](PATH/APPSEC/APPSEC-012.03/README.md) | NETSEC-009.03 [Apache TLS and mTLS](PATH/NETSEC/NETSEC-009.03/README.md)<br>APPSEC-009.03 [Sessions and tokens](PATH/APPSEC/APPSEC-009.03/README.md) |
| Data security and recovery | DATA-001.02 [Backup plan](PATH/DATA/DATA-001.02/README.md)<br>GRC-001.01 [Assets and CIA](PATH/GRC/GRC-001.01/README.md) | DATA-002.03 [Restore and verify](PATH/DATA/DATA-002.03/README.md)<br>LOG-005.01 [Plaintext exposure](PATH/LOG/LOG-005.01/README.md)<br>NETSEC-006.04 [TLS session secrets](PATH/NETSEC/NETSEC-006.04/README.md)<br>NETSEC-009.03 [Apache TLS and mTLS](PATH/NETSEC/NETSEC-009.03/README.md) | DATA-003.04 [Recovery and continuity](PATH/DATA/DATA-003.04/README.md)<br>DATA-004.05 [Assess a data breach and rehearse the response](PATH/DATA/DATA-004.05/README.md) |
| GRC, risk and security management | GRC-001.01 [Assets and CIA](PATH/GRC/GRC-001.01/README.md)<br>GRC-004.01 [Cloud security: responsibility and evidence](PATH/GRC/GRC-004.01/README.md) | GRC-002.03 [Risk and CIS control](PATH/GRC/GRC-002.03/README.md)<br>GRC-003.04 [Prioritise improvements](PATH/GRC/GRC-003.04/README.md)<br>DEFSEC-006.03 [BYOD risk and guidance](PATH/DEFSEC/DEFSEC-006.03/README.md)<br>GRC-005.03 [Record a risk, control and evidence in a GRC tool](PATH/GRC/GRC-005.03/README.md)<br>DEFSEC-007.03 [Replace repeated permission fixes with a preventive export control](PATH/DEFSEC/DEFSEC-007.03/README.md) | NETSEC-007.03 [Change and rollback](PATH/NETSEC/NETSEC-007.03/README.md)<br>NETSEC-008.04 [Network audit](PATH/NETSEC/NETSEC-008.04/README.md)<br>DATA-003.04 [Recovery and continuity](PATH/DATA/DATA-003.04/README.md)<br>LOG-014.05 [Escalation and lessons learned](PATH/LOG/LOG-014.05/README.md)<br>DATA-004.05 [Assess a data breach and rehearse the response](PATH/DATA/DATA-004.05/README.md) |
| OT and IoT security | OT-001.02 [Water tank](PATH/OT/OT-001.02/README.md)<br>OT-002.03 [Cooling control](PATH/OT/OT-002.03/README.md)<br>OT-004.03 [MQTT telemetry](PATH/OT/OT-004.03/README.md) | OT-003.03 [Visual HMI](PATH/OT/OT-003.03/README.md)<br>OT-005.04 [Node-RED](PATH/OT/OT-005.04/README.md) | OT-006.05 [Optional OpenPLC project](PATH/OT/OT-006.05/README.md)<br>OT-007.05 [Visual process and detection](PATH/OT/OT-007.05/README.md) |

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

Add an English `EXERCISES/PATH/<primary-area>/<exercise-code>/README.md` (nested subtopics are supported)
and publish the matching Danish Notion student page. Follow [AGENTS.md](AGENTS.md)
and complete metadata/progression before publication. Run `python EXERCISES/validate.py`.
The portal discovers content without frontend edits; see the
[authoring and sync guide](../INSTALLFILES/docs/exercises-portal.md).

## Sources and further development

The [Wireshark protocol analysis roadmap](../EXERCISES/PATH/NETSEC/plan.md)
plans additional standalone capture tasks for HTTPS/TLS, DHCP, DNS, TCP,
ARP/ICMP, QUIC/HTTP3 and IPv6, building on the OSPF analysis exercises. Planned
topics are not completed student exercises. Subjects and official goals guide
selection; tasks without a direct match remain extra exercises in their path.

The [IU coverage roadmap](../INSTALLFILES/docs/iu-exercise-coverage.md) tracks the
remaining source areas and the work needed to bring all course tasks into this
library over time. Publication of a guide and successful lab validation are
tracked separately.

Several concrete tasks are independently written adaptations inspired by [Alexandra Instituttet / IU-kursus](https://github.com/alexandrainst/IU-kursus); individual pages link to the relevant source. Older course UI paths, addresses and Wazuh4.x assumptions are not installation guarantees for this lab. Use the actual installed versions and prove collection/detection. Further IU tasks and links from future Notion H3/H4/H5 courses are roadmap work; no validated curriculum mapping is claimed.

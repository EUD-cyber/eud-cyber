# IU course exercise coverage roadmap

## Goal and scope

Use [Alexandra Instituttet's IU course](https://github.com/alexandrainst/IU-kursus)
as an optional source of examples for the CyberLab exercise programme, with an
English student page and explicit prerequisites. Subjects and official learning
objectives take priority; reproducing every IU task is not a completion target.
This inventory supports staged adaptation, not a claim that every
source task has already been extracted, implemented or lab-tested. The Notion
Exercises roadmap tracks delivery and later H3/H4/H5 curriculum review.

The source tree reviewed for this inventory was
`23a3920e4cc429ff9bd7c02e543d7e86f945fa5e`. Record source file and reviewed
commit for each task during the detailed census. Student/teacher copies and
Markdown/Word conversions must be reconciled rather than counted as separate
exercises. Inspect slides and PDF assignments as well as README files.

## Coverage groups

“Published” below means an adapted student guide exists. It does not establish
equivalence with every source task or successful end-to-end testing in a lab.

| Source area | Published CyberLab material | Remaining inventory/adaptation work |
|---|---|---|
| Kursus-1-presentations | Asset/CIA, risk/CIS and prioritisation; cloud transparency, GRC-tool and preventive-process tasks | Reconcile individual slide cases and remaining standards/policy tasks; do not count broad topic overlap as complete source coverage |
| GNS3 and Kursus-2 network tasks | Network segmentation; ARP; service publication/zone policy | Reconcile every numbered task; add Telnet-specific disposable setup; separate GNS3 platform installation from learning outcome |
| Kursus-2 Wireshark-TLS | TLS session keys and existing legacy RSA material | Verify every supplied capture/key pair and remaining questions |
| Kursus-2 app-sec/powershell | No dedicated PowerShell evaluation guide | Adapt unsafe expression evaluation; document optional runtime/container and isolated test data |
| Kursus-2 dependency examples | Java dependency triage; container SBOM | Inventory remaining report questions and remediation extensions; do not redistribute tool caches/binaries |
| Kursus-2 presentations | Several network/web themes covered elsewhere | Read slide exercises and map duplicates or missing tasks individually |
| Kursus-3 day 1 session 1 | Wireshark/PCAP, Ubuntu log chain, Windows local-logon and Windows-to-Wazuh tasks | Windows VM/compatible agent remain explicit extra preparation; reconcile remaining OS-log and teacher/student variants |
| Kursus-3 day 1 session 2 | Wazuh log chain, SSH detector, FIM | Map each source task; adapt current 5.x collection, rule testing and queries |
| Kursus-3 day 1 session 3 | Suricata, IPS and incident timeline | Inventory remaining IDS/IPS tasks, prevention tests and sensor placement; prove actual visibility |
| Kursus-3 day 1 session 4 | RADIUS/LDAP, identity lifecycle, authorization and isolated accounting with a simulated NAS | Real switch/AP/OPNsense accounting integration still needs a supported setup and actual session validation |
| Kursus-3 day 2 | Juice Shop/proxy, SQLi, XSS, business logic, session boundaries and token-after-password-change task | Reconcile remaining named challenges, unsigned JWT and password tasks against the installed version |
| Kursus-3 day 3 and presentations | No claim of full coverage | Inspect all slide/attachment tasks and assign unique coverage entries |
| Kursus-4 day 1 | Scanning, T-Pot, optional OpenVAS, PCAP investigation and incident timeline | Reconcile student/solution variants and capture archive; adapt historical log data; assess optional OSINT tools |
| Kursus-4 day 2 | WAF/DVWA, web proxy, scoped ZAP/WAF comparison and SBOM | Reconcile remaining source-specific scanning/exclusion/false-positive tasks; verify actual audit logs and mounted configuration |
| Kursus-4 day 3 | Linux least privilege, DNS/firewall and a fictional breach/regulatory tabletop | Reconcile remaining GDPR/ISO/NIS source cases and policy tasks; the new tabletop is not a one-to-one reproduction |
| OpenSSL | No dedicated ciphertext exercise | Inspect the binary artifact; determine instructor-supplied password/objective before writing commands |
| Passwords | Kali password-recovery guide | Map all John/ZIP variants and compare supplied files, wordlists and outcomes |

## Delivery stages

1. **Census:** one entry per distinct source task, including slide/PDF/Word tasks,
   source path/commit, title and duplicate relationships. Retain incomplete source
   tasks as explicit design work instead of silently dropping them.
2. **Mapping:** link to an existing English exercise or specify a new folder.
   Record required VM/service, manual downloads, versions and missing prerequisites.
   Windows, Wi-Fi or other optional environments remain tracked even if absent
   from the default lab. Prefer existing VMs and opt-in Compose projects.
3. **Authoring:** write an independent English guide with setup, scoped tasks,
   evidence, cleanup and source attribution. Check upstream reuse terms before
   copying assets. Keep instructor solutions separate from student material.
4. **Validation:** review commands and dependencies, run the exercise in the lab,
   record versions and observed results, and check links/portal discovery.
5. **Curriculum:** obtain the actual H3/H4/H5 objectives, assign reviewed references
   and difficulty, then link from Notion. Empty metadata makes no coverage claim.

Each task should have a status: inventoried, mapped, awaiting prerequisite,
authored, lab-tested or published. Publication and lab-test evidence are separate
fields. Completion requires every distinct source task to have an English
CyberLab activity or an explicit tracked prerequisite/adaptation plan; the final
delivery goal remains implementing those pending activities, not just listing them.

## Current expansion

As of 2026-12-13 the catalogue contains 67 independently selectable exercises
(68 README pages including the overview), with English guides in Git and Danish
Notion counterparts, distributed across the nine agreed learning paths.

The latest eight cover cloud responsibility/evidence, a CISO Assistant risk
register, a preventive export-permission process, local Windows logons,
Windows-to-Wazuh correlation, simulated-NAS accounting, token use after password
change and a fictional data-breach tabletop. Their metadata states exact partial
Hx/subject/goal alignment. New Danish rows start at `Kontrolleret = Nej`.

The GRC and Windows environments require explicit additional preparation. The
accounting project and export writer have automated behavioural checks; these
are separate from full student/instructor validation of all eight activities.
Remaining work includes PowerShell expression evaluation, OSINT, JIT/federated
search, IoT endpoint management and detailed reconciliation of source variants.

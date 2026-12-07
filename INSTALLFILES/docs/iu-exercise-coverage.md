# IU course exercise coverage roadmap

## Goal and scope

Bring every exercise in [Alexandra Instituttet's IU course](https://github.com/alexandrainst/IU-kursus)
into the CyberLab exercise programme over time, with an English student page and
explicit prerequisites. This is a staged adaptation, not a claim that every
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
| Kursus-1-presentations | No dedicated policy/governance series | Extract risk, regulation and standards tasks; design evidence and case studies |
| GNS3 and Kursus-2 network tasks | Network segmentation; ARP; service publication/zone policy | Reconcile every numbered task; add Telnet-specific disposable setup; separate GNS3 platform installation from learning outcome |
| Kursus-2 Wireshark-TLS | TLS session keys and existing legacy RSA material | Verify every supplied capture/key pair and remaining questions |
| Kursus-2 app-sec/powershell | No dedicated PowerShell evaluation guide | Adapt unsafe expression evaluation; document optional runtime/container and isolated test data |
| Kursus-2 dependency examples | Java dependency triage; container SBOM | Inventory remaining report questions and remediation extensions; do not redistribute tool caches/binaries |
| Kursus-2 presentations | Several network/web themes covered elsewhere | Read slide exercises and map duplicates or missing tasks individually |
| Kursus-3 day 1 session 1 | Wireshark, plaintext and other PCAP pages; Wazuh log chain | Reconcile OS-log and teacher/student variants; investigate remaining platform-specific tasks |
| Kursus-3 day 1 session 2 | Wazuh log chain, SSH detector, FIM | Map each source task; adapt current 5.x collection, rule testing and queries |
| Kursus-3 day 1 session 3 | Suricata, IPS and incident timeline | Inventory remaining IDS/IPS tasks, prevention tests and sensor placement; prove actual visibility |
| Kursus-3 day 1 session 4 | RADIUS/LDAP, identity lifecycle and authorization | Complete accounting exercise design and verify supported integrations |
| Kursus-3 day 2 | Juice Shop, proxy/DevTools, business logic and role enforcement | Expand challenge-specific SQLi, XSS, JWT/session, input-validation and password tasks; match installed version |
| Kursus-3 day 3 and presentations | No claim of full coverage | Inspect all slide/attachment tasks and assign unique coverage entries |
| Kursus-4 day 1 | Scanning, T-Pot, optional OpenVAS, PCAP investigation and incident timeline | Reconcile student/solution variants and capture archive; adapt historical log data; assess optional OSINT tools |
| Kursus-4 day 2 | WAF/DVWA, web proxy, SBOM | Complete ZAP/scanning and WAF exclusion/false-positive exercises; verify actual audit logs and mounted configuration |
| Kursus-4 day 3 | Linux least privilege; DNS/firewall comparison | Extract GDPR/ISO/NIS case work and remaining policy tasks; review against current official material |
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

Ten additional English pages cover FIM, an incident timeline, DNS filtering,
ARP, service publication, LDAP lifecycle, authorization, Juice Shop business
logic, Java dependency triage and TLS session keys. The catalogue now has 40
README pages including its overview. These are authored exercise guides awaiting
instructor lab validation; no extra VMs, automatic attack services or completed
Wazuh alarm rules are installed by adding the documentation.

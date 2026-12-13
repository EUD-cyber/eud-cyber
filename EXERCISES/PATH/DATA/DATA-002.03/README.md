# DATA-002.03 · Restore data and test the result

**Exercise code:** DATA-002.03 · **Difficulty:** 03 — Medium.

## Purpose

Timed restore record, successful and failed verification, limitations and a tested checklist. This is an authored lab guide awaiting instructor/lab validation. No new VM, scanner, policy or detector is installed by publishing this page.

## Lab requirements

- One assigned Ubuntu guest: AppSrv01 or VulnSrv02; GuacVM/guest-console access.
- Prepare the exercise files, accounts or earlier evidence stated below. These Linux tasks do not require a Windows VM or a Wazuh deployment.
- The backup archive/manifest from the prerequisite and a new empty restore directory.

## CyberLab preparation

### Required components and network

Use one existing Ubuntu guest (AppSrv01 or VulnSrv02), plus OPNsense/GuacVM for management. No extra VM or backup product is installed by this guide. Open the guest terminal, confirm `hostname`, `ip -br addr`, `date -u`, `python3 --version`, `tar --version` and `sha256sum --version`. Create a private working folder with `mkdir -p ~/cyberlab-evidence`. Store only synthetic files there. Use the archive and manifest from the prerequisite. Create a NEW empty restore directory; never extract over the original files. No whole-VM restore is required.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Required knowledge and preceding exercises

Archive paths, hash verification, ownership and recovery objectives.

- [Design and verify a small backup](../DATA-001.02/README.md)

## Tasks

1. Record the requested recovery point and start UTC time. Inspect archive filenames before extracting; reject unexpected absolute/traversal paths or unrelated content.

2. Extract into your new directory using `tar -xzf /absolute/path/backup-demo.tar.gz -C /absolute/path/new-restore-directory`. Run `sha256sum -c SHA256SUMS` from the restored directory and open every restored file.

3. Compare content, permissions and ownership with your expected inventory. Explain what hashes do not establish, such as service consistency, key availability or successful application startup.

4. On a COPY of the restored set, change one file, rerun verification and capture the failure. Restore the copy again from the intact archive and verify success.

5. Measure recovery duration and compare with RTO/RPO. Write a usable recovery checklist including access, restore location, verification, rollback and who accepts the result.

## Evidence and acceptance

Timed restore record, successful and failed verification, limitations and a tested checklist. Report actual results, uncertainty and unavailable prerequisites separately. A published guide is not a passed lab test.

## Cleanup

Retain report and an agreed recovery copy; delete only your named test restore folders.

## Sources

[Technical reference](https://www.gnu.org/software/tar/manual/html_node/extract.html). These are independently authored lab tasks; use the reference for actual version requirements. Goal wording and exact Hx/subject links are shown in the portal metadata; alignment is partial, not certification.

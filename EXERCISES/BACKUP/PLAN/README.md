# DATA-001.02 · Design and verify a small backup

**Exercise code:** DATA-001.02 · **Difficulty:** 02 — Easy / medium.

## Purpose

Archive inventory, hashes, RPO/RTO/retention table and a truthful copy-location diagram. This is an authored lab guide awaiting instructor/lab validation. No new VM, scanner, policy or detector is installed by publishing this page.

## Lab requirements

- One assigned Ubuntu guest: AppSrv01 or VulnSrv02; GuacVM/guest-console access.
- Prepare the exercise files, accounts or earlier evidence stated below. These Linux tasks do not require a Windows VM or a Wazuh deployment.
- Python 3, tar and sha256sum; a private backup/evidence directory.

## CyberLab preparation

### Required components and network

Use one existing Ubuntu guest (AppSrv01 or VulnSrv02), plus OPNsense/GuacVM for management. No extra VM or backup product is installed by this guide. Open the guest terminal, confirm `hostname`, `ip -br addr`, `date -u`, `python3 --version`, `tar --version` and `sha256sum --version`. Create a private working folder with `mkdir -p ~/cyberlab-evidence`. Store only synthetic files there.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Required knowledge and preceding exercises

Files, permissions, hashes and the distinction between a copy and an independent backup.

No preceding exercise is mandatory.

## Tasks

1. Create a uniquely named exercise directory with three small text files representing configuration, application data and an operating note. Keep the originals unchanged during this task.

2. Write a protection table: owner, confidentiality, acceptable data loss (RPO), acceptable recovery time (RTO), destination, retention and restore test. Explain which parts of 3-2-1-1-0 your lab can actually demonstrate.

3. From that directory record `sha256sum *.txt > SHA256SUMS`, then create an archive containing the three files and manifest using `tar -czf ../backup-demo.tar.gz FILE1.txt FILE2.txt FILE3.txt SHA256SUMS` with your actual filenames. Do not include production credentials.

4. List the archive with `tar -tzf ../backup-demo.tar.gz`. Copy it to an instructor-approved independent lab destination if available. A second folder on the same VM is only a local copy; a Proxmox snapshot on the same storage is not an independent backup.

5. Explain how you would protect backup access and keys, retain older versions and detect failed jobs. Record any unavailable independent/offline copy as a limitation rather than claiming the full strategy is implemented.

## Evidence and acceptance

Archive inventory, hashes, RPO/RTO/retention table and a truthful copy-location diagram. Report actual results, uncertainty and unavailable prerequisites separately. A published guide is not a passed lab test.

## Cleanup

Keep the agreed archive for the restore exercise; remove only your own temporary source directory afterwards.

## Sources

[Technical reference](https://pve.proxmox.com/pve-docs/chapter-vzdump.html). These are independently authored lab tasks; use the reference for actual version requirements. Goal wording and exact Hx/subject links are shown in the portal metadata; alignment is partial, not certification.

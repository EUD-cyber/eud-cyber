# DEFSEC-007.03 · Replace repeated permission fixes with a preventive export control

**Exercise code:** DEFSEC-007.03 · **Difficulty:** 03 — Medium.

This is an independently selectable exercise; complete its explicit prerequisites first.

## Purpose

Measure a recurring permission error, implement a preventive creation step and verify its limits.

## Lab requirements

- One assigned Ubuntu guest: AppSrv01 or VulnSrv02; GuacVM/guest-console access.
- Prepare the exercise files, accounts or earlier evidence stated below. These Linux tasks do not require a Windows VM or a Wazuh deployment.
- Python 3, stat, curl and the export_training.py helper.

## CyberLab preparation

### Required components and network

Use one assigned Ubuntu AppSrv01/VulnSrv guest and GuacVM/Kali for terminal access. Python 3, stat and curl are required; check python3 --version and stat --version. Use only a newly created private training directory. No production exports, scheduler or new VM is needed.

### Setup before starting

Download the reviewed export_training.py file using the commands below. Inspect it before execution. Work as your normal guest user, not root or the Proxmox administrator. The script creates only synthetic content and refuses to overwrite an existing path.

### Ready check and reset

Confirm pwd and hostname, create the private directory and record its original umask. Confirm a fresh synthetic export is created and its mode can be read. Preserve evidence and remove only the named files you created; restore the shell's original umask.

## Prerequisites and progression

**Required knowledge:** Linux file modes, umask, Python basics and a before/after test.

**Complete first:** [Linux least privilege](../../LINUX-PRIVILEGES/README.md)

**Recommended before:** [Assess a risk and verify one hardening control](../../RISK/CIS-CONTROL/README.md)

**Continue with:** [Prioritise security improvements for management](../../RISK/PRIORITISATION/README.md)

## Tasks

1. State the problem: every daily export is accidentally world-readable, and staff repair it after creation. Set the acceptance criterion: every new export is a regular file with mode `600` from creation. Explain that directory traversal permissions also matter.
2. On the assigned Linux guest create a fresh workspace and retrieve the supplied control:

```bash
mkdir -m 700 ~/cyberlab-process-control
cd ~/cyberlab-process-control
original_umask=$(umask)
curl -fL https://raw.githubusercontent.com/EUD-cyber/eud-cyber/main/INSTALLFILES/TESTFILES/PROACTIVE-CONTROL/export_training.py -o export_training.py
less export_training.py
```

3. Measure five simulated runs of the old process. A private parent directory deliberately contains this example; no real records are used:

```bash
umask 022
for i in 1 2 3 4 5; do printf 'synthetic-only\n' > "before-$i.csv"; done
stat -c '%a %n' before-*.csv
```

Record the number failing the file-mode criterion. Explain why this does not prove that another user could traverse the private parent directory. Describe the manual repair workload and the interval before repair.

4. Replace the creation step with the supplied preventive writer, keeping the same permissive shell umask:

```bash
for i in 1 2 3 4 5; do python3 export_training.py "after-$i.csv"; done
stat -c '%a %n' after-*.csv
python3 export_training.py after-1.csv --check
```

5. Repeat creation of `after-1.csv`: expect refusal and unchanged contents. Change only `after-2.csv` to mode `644`, run `--check`, note the nonzero exit, then restore `600`. This proves that detection of later drift is separate from prevention at creation; the script is not a running monitoring service.
6. Compare failing-run counts before/after. Write a short revised runbook with an owner, the new creation command, a verification step, an escalation condition and rollback. Have a peer run the commands for a fresh sixth export. Do not schedule it system-wide.

## Evidence and acceptance

Submit before/after modes and counts, duplicate-path refusal, drift detection, the peer's result and the runbook. Discuss the script's limits: later chmod, copying to another system and an unprotected parent directory still require controls.

## Cleanup

Restore with `umask "$original_umask"`. After saving evidence remove only your `before-1.csv` through `before-5.csv`, `after-1.csv` through `after-5.csv`, peer test file and downloaded script. Do not recursively remove another directory.

## Learning paths and curriculum

**Paths:** Defensive security and hardening; GRC, risk and security management. See the [learning-path overview](../../README.md#learning-paths).

- **H3 / Information and Cybersecurity 3 / goals 7**. [Curriculum source](https://cyber-otter-be5.notion.site/429b5effe0a8802c8be2c66c5dd518c0).
  - 7: Lærlingen kan anvende IT-procesoptimering, fra reaktiv til proaktiv, med henblik på forbedring af IT-processer ved at skifte fokus fra at reagere til at forebygge gennem bedre planlægning og forvaltning.
- **H4 / Information and Cybersecurity 3 / goals 7**. [Curriculum source](https://cyber-otter-be5.notion.site/429b5effe0a880d7a052e6f71344a831).
  - 7: Lærlingen kan anvende IT-procesoptimering, fra reaktiv til proaktiv, med henblik på forbedring af IT-processer ved at skifte fokus fra at reagere til at forebygge gennem bedre planlægning og forvaltning.

**Partial coverage:** Measure repeated synthetic export-permission failures, replace reactive repair with a preventive process, and record acceptance checks, ownership and residual risk. This is not certification of the complete objective.

## Sources and validation status

- [Python: os.open](https://docs.python.org/3/library/os.html#os.open)

Independently authored teaching material; source/version references were reviewed on 2026-12-13. Publication and automated asset checks are not a completed classroom lab. The Danish manual verification field starts at **Kontrolleret = Nej**; only the instructor changes it after verification.

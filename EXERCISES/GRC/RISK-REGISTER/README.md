# GRC-005.03 · Record a risk, control and evidence in a GRC tool

**Exercise code:** GRC-005.03 · **Difficulty:** 03 — Medium.

This is an independently selectable exercise; complete its explicit prerequisites first.

## Purpose

Use CISO Assistant to link an asset, risk scenario, applied control and review evidence.

## Lab requirements

- Kali/GuacVM browser; a separate Ubuntu VM with Docker/Compose and CISO Assistant Community.
- Install/start CISO Assistant manually and prepare a student account/domain. The GRC instance is not supplied by the default lab.

## CyberLab preparation

### Required components and network

Use Kali/GuacVM with a browser plus an instructor-prepared CISO Assistant Community instance on a dedicated Ubuntu guest. That guest, Docker, the GRC application and an authorised student account are extra prerequisites; they are not installed by CyberLab. No paid cloud service is needed.

### Setup before starting

The administrator follows the complete GRC-LAB setup below, reviews the upstream revision, starts the containers and provides a class domain/workspace with risk/control/evidence edit permission. Use the documented SSH tunnel and https://localhost:8443 rather than an internet-exposed instance. Record the version and actual object labels.

### Ready check and reset

Log in as the student, create and reopen a disposable record in your own class scope, then remove it. If this fails, stop and resolve preparation; a spreadsheet is not a substitute for this tool exercise. Export your evidence before deleting your own exercise objects. Stop a dedicated instance only with the administrator's agreement.

## Prerequisites and progression

**Required knowledge:** Risk statements, likelihood/impact, control ownership and residual risk.

**Complete first:** [Asset inventory and CIA impact](../../RISK/ASSETS-CIA/README.md)

**Recommended before:** [Cloud security: responsibility and evidence](../../CLOUD/SHARED-RESPONSIBILITY/README.md)

**Continue with:** [Prioritise security improvements for management](../../RISK/PRIORITISATION/README.md)

## Installation and access

Follow the [complete Linux/Compose setup](../../../INSTALLFILES/DOCKERFILES/GRC-LAB/README.md). It includes retrieval, startup, student permissions, browser access, readiness and shutdown. An unavailable GRC instance is a blocking prerequisite.

Run on the dedicated Ubuntu guest after installing the instructor-approved Docker/Compose/Git prerequisites:

```bash
sudo docker version
sudo docker compose version
git clone --single-branch -b main https://github.com/intuitem/ciso-assistant-community.git ~/cyberlab-grc
cd ~/cyberlab-grc
git rev-parse HEAD
less docker-compose.sh
less docker-compose.yml
sudo docker compose config --quiet
```

Review and record the fetched revision and image references; use an approved release/revision for a repeatable class. After review, run `sudo bash ./docker-compose.sh` and follow its interactive administrator creation. Use lab-only credentials. Check `sudo docker compose ps` and save image IDs. From Kali run `ssh -N -L 8443:127.0.0.1:8443 learner@GRC-LAN-IP`, replacing the account/address, and keep it open. Open `https://localhost:8443` in Kali. Check the lab certificate; do not install it as a machine-wide trusted CA. The administrator grants student edit access to the class domain. Reopen a test record before proceeding. A healthy container alone is insufficient. Stop a dedicated instance with `sudo docker compose down`, retaining its database files/volumes, and close the tunnel with Ctrl+C. Do not delete shared domains or database folders.

## Case and tasks

Use a fictional wholesaler's order-export folder. Synthetic CSV exports are readable by more staff than their jobs require. Sales needs exports during working hours; the business owner must approve access and residual risk. Use your prerequisite asset inventory.

1. In your class domain create an asset named `TRAINING-OrderExport-<initials>` and a scoped risk assessment. Choose a supported risk matrix, record its scale, and identify an owner; do not compare scores from different scales.
2. Add a risk scenario: a staff account accesses an unnecessary order export. Record threat, weakness, business consequence, existing controls and initial likelihood/impact. State which facts are assumptions.
3. Add an applied control to restrict exports to the intended role. Assign an owner, target date and implementation status. Link the control to the risk scenario using the tool's supported relation. Explain how your version represents that relation.
4. Attach/link two labelled evidence records: an invented policy/design document and a planned positive/negative access test. Mark both **planned/synthetic**, not proof of implementation. Save, leave the page and reopen it to verify persistence.
5. A peer reviews the objects. They must be able to navigate from the risk to its control, owner and evidence, and identify what is still missing. Correct one recorded weakness and retain before/after screenshots or the available history.
6. Record a residual-risk proposal conditional on successful implementation and testing. Do not mark the control implemented merely because it was entered in the tool. Write the business owner's approval decision as a simulated decision.

## Evidence and acceptance

Submit the tool version, object identifiers, selected matrix, initial/residual rationale, linked control and two clearly labelled evidence records. Include the peer's finding and correction. A CSV exported outside the tool without saved linked objects is insufficient.

## Cleanup

Export your submission, then remove only your `TRAINING-...` objects if the instructor requests a reset. Retain shared frameworks and other students' work. Log out and close the tunnel.

## Learning paths and curriculum

**Paths:** GRC, risk and security management. See the [learning-path overview](../../README.md#learning-paths).

- **H3 / Information and Cybersecurity 3 / goals 4**. [Curriculum source](https://cyber-otter-be5.notion.site/429b5effe0a8802c8be2c66c5dd518c0).
  - 4: Lærlingen kan anvende et governance, risk and compliance tool.
- **H4 / Information and Cybersecurity 3 / goals 4**. [Curriculum source](https://cyber-otter-be5.notion.site/429b5effe0a880d7a052e6f71344a831).
  - 4: Lærlingen kan anvende et governance, risk and compliance tool.

**Partial coverage:** Use a real GRC tool to record risk assessment, control ownership, implementation evidence and residual risk; a spreadsheet alone does not satisfy this task. This is not certification of the complete objective.

## Sources and validation status

- [CISO Assistant Community](https://github.com/intuitem/ciso-assistant-community)

Independently authored teaching material; source/version references were reviewed on 2026-12-13. Publication and automated asset checks are not a completed classroom lab. The Danish manual verification field starts at **Kontrolleret = Nej**; only the instructor changes it after verification.

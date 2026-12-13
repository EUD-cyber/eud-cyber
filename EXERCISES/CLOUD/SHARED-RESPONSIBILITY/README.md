# GRC-004.01 · Cloud security: responsibility and evidence

**Exercise code:** GRC-004.01 · **Difficulty:** 01 — Easy.

This is an independently selectable exercise; complete its explicit prerequisites first.

## Purpose

Compare control ownership and available security evidence across IaaS, PaaS and SaaS.

## Lab requirements

- Kali/GuacVM or a school workstation with a browser and text editor/spreadsheet.
- Document/tabletop exercise: no extra lab VM, Windows installation or cloud subscription is required.

## CyberLab preparation

### Required components and network

Use GuacVM/Kali or a school workstation with a browser and a text editor/spreadsheet. This is a document exercise: no cloud subscription, payment card, VM deployment or production account is required. Internet access is only for the official source below.

### Setup before starting

Create a private evidence folder and an empty responsibility matrix. Read the three fictional service descriptions in this page. Open the official shared-responsibility reference; record its URL and access date. Do not upload student or real business data to a cloud service.

### Ready check and reset

Check that you can save and reopen the matrix and distinguish the three service models. If internet is unavailable, the instructor must supply a dated reference copy. Save your submission and close the documents; no services or cloud resources need cleanup.

## Prerequisites and progression

**Required knowledge:** Basic accounts, access control, operating systems and backups.

**Complete first:** None.

**Recommended before:** [Asset inventory and CIA impact](../../RISK/ASSETS-CIA/README.md)

**Continue with:** [Record a risk, control and evidence in a GRC tool](../../GRC/RISK-REGISTER/README.md)

## Case and tasks

A fictional Danish wholesaler compares three alternatives for its order system:

- **A — IaaS:** the supplier provides virtual infrastructure; the company's team installs Linux, its application and database.
- **B — PaaS:** the supplier operates the application runtime and managed database; the company deploys its code and configures identities and data access.
- **C — SaaS:** the supplier operates the order application; the company administers its tenant, users, sharing and export settings.

These are exercise assumptions, not actual supplier contracts.

1. Make a matrix with the three alternatives as columns. Add rows for physical security, guest OS updates, application updates, identity/MFA, data classification, access/sharing, backup/restore and security logs. For every cell state **customer**, **supplier**, **shared** or **contract-dependent**, and explain who configures and verifies the control. Use the reference to challenge your first answer.
2. The sales team claims: “The supplier is certified, so we no longer need to check access or backups.” Identify three weaknesses in that claim. Distinguish provider assurance from evidence that this tenant's configuration works.
3. For each alternative request two concrete pieces of security evidence, such as a tenant access review, a dated restore result, an audit-log export or the scope/date of an assurance report. State who can obtain it and what it cannot prove. Do not invent a real certification.
4. Design one verification per alternative without opening a cloud account: specify the exact test, required permission, expected evidence and a failure criterion. For example, how would you verify that a departed employee has lost access?
5. Recommend an alternative for a company with two IT staff. State two assumptions, two remaining visibility gaps and who must resolve them before purchase.

## Evidence and acceptance

Submit the explained eight-row matrix, six evidence requests, three verification designs and a short recommendation. An answer must discuss visibility and uncertainty, not only name IaaS/PaaS/SaaS. There is no single compulsory commercial product choice. A peer should be able to trace every responsibility claim to a case assumption or a cited source.

## Cleanup

Keep the synthetic case and your submission locally. Close the files; no cloud account should have been created.

## Learning paths and curriculum

**Paths:** GRC, risk and security management; Defensive security and hardening. See the [learning-path overview](../../README.md#learning-paths).

- **H3 / Information and Cybersecurity 3 / goals 3**. [Curriculum source](https://cyber-otter-be5.notion.site/429b5effe0a8802c8be2c66c5dd518c0).
  - 3: Lærlingen kan forklare sikkerhedsgennemsigtighed inden for cloud computing.
- **H4 / Information and Cybersecurity 3 / goals 3**. [Curriculum source](https://cyber-otter-be5.notion.site/429b5effe0a880d7a052e6f71344a831).
  - 3: Lærlingen kan forklare sikkerhedsgennemsigtighed inden for cloud computing.

**Partial coverage:** Explain cloud security transparency using a responsibility matrix, evidence requests and explicit visibility limits for three service models. This is not certification of the complete objective.

## Sources and validation status

- [Microsoft: shared responsibility](https://learn.microsoft.com/en-us/azure/security/fundamentals/shared-responsibility)

Independently authored teaching material; source/version references were reviewed on 2026-12-13. Publication and automated asset checks are not a completed classroom lab. The Danish manual verification field starts at **Kontrolleret = Nej**; only the instructor changes it after verification.

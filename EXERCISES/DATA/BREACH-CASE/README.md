# DATA-004.05 · Assess a data breach and rehearse the response

**Exercise code:** DATA-004.05 · **Difficulty:** 05 — Hard.

This is an independently selectable exercise; complete its explicit prerequisites first.

## Purpose

Analyse a fictional export exposure, assess applicable obligations and rehearse containment and communication decisions.

## Lab requirements

- Kali/GuacVM or a school workstation with a browser and text editor/spreadsheet.
- Document/tabletop exercise: no extra lab VM, Windows installation or cloud subscription is required.

## CyberLab preparation

### Required components and network

Use GuacVM/Kali or a school workstation with a browser, text editor and spreadsheet. This is a tabletop exercise with entirely fictional evidence included below. No attack, real personal data, cloud account or regulator submission is needed. Internet access is required for current official legal guidance, or the instructor supplies dated copies.

### Setup before starting

Create private timeline, decision-log and applicability-matrix documents. Assign incident coordinator, technical investigator and privacy/business-owner roles among peers; one student can perform the roles sequentially. Record source URLs, access dates and the difference between case facts and unknowns. Read the full timeline before deciding what happened.

### Ready check and reset

Confirm that the case is synthetic and your team can distinguish exposed data, observed retrieval and unproven further use. Validate legal assertions against the official sources instead of treating all regimes as automatically applicable. Save the exercise decision log and close the files; send no messages or notifications to real people or authorities.

## Prerequisites and progression

**Required knowledge:** Data classification, incident timelines, risk to individuals and escalation.

**Complete first:** None.

**Recommended before:** [Asset inventory and CIA impact](../../RISK/ASSETS-CIA/README.md); [Observe and report a known security event](../../INCIDENT/OBSERVATION/README.md)

**Continue with:** [Escalation, specialist handover and lessons learned](../../INCIDENT/HANDOVER/README.md)

## Fictional evidence

The Danish wholesaler Nordhandel processes EU customers' names, work emails, postal addresses and invoice references. It is the controller for this case. No payment-card details, health records or passwords are in the export. All times are UTC on the same fictional Monday:

| Time | Recorded fact |
|---|---|
| 09:00 | Order export job writes a CSV containing 600 customer rows. |
| 09:05 | An operator enables an unauthenticated sharing link by mistake. |
| 09:20 | Access log records two HTTP200 GETs, each 48,000 bytes, from documentation address 203.0.113.10. |
| 09:30 | A monitoring alert reports unexpected public sharing. It has not yet been investigated. |
| 09:45 | An investigator verifies the link returned the export and informs the incident coordinator. |
| 09:50 | The operator disables the link; an unauthenticated retest returns 403. |
| 10:10 | The privacy owner receives the timeline; further use and recipient identity remain unknown. |

The addresses are examples, not targets. Two GETs do not establish two separate people. The records do not establish the exact legal awareness time; assess that explicitly.

## Tasks

1. Build an evidence/assumption/unknown table and a timeline. Separate exposure, retrieval and downstream misuse. State how 600 records relates to an as-yet unverified number of affected people and assess possible harm to them.
2. Make an applicability matrix for GDPR, Danish bookkeeping obligations and HIPAA. Cite current official sources and explain scope, not only deadlines. For the main case, determine which facts support each regime and which do not. Assess a separate variant where the operator is a business associate handling US ePHI for a HIPAA-covered provider; explain why a US reference alone would not have established this.
3. Using GDPR Articles 33/34 and the Danish authority's guidance, draft the notification/communication assessment: relevant awareness point, risk/high-risk reasoning, deadline calculation if applicable, missing facts, decision owner and information still to be supplied. The authority describes notification without undue delay and, where feasible, within 72 hours, with a risk-based exception; do not treat every alert as an automatic notification. Assess communication to affected individuals separately.
4. Explain how containment and retention differ: disabling a link is compatible with preserving original invoices, audit evidence and applicable bookkeeping records. Propose access, integrity and retention controls. Do not prescribe blanket deletion of everything involved in the incident.
5. Write and use a one-page response policy: revoke unintended sharing, verify unauthenticated denial, preserve evidence, assess other valid sessions/links, escalate to the privacy owner and schedule a reviewed follow-up. Include a positive authorised-access test and a negative unauthenticated test. Mark technical actions as planned/simulated unless a real lab test was performed.
6. Rehearse a 10-minute tabletop with a peer. At minute 5 add: “A customer says their address was used in a scam.” Record how confidence, risk and decisions change without treating that report as proven causation. Have the privacy-owner role approve or challenge the simulated decision; revise one policy gap.

## Evidence and acceptance

Submit the timeline, applicability matrix (including the US variant), risk/notification decision, revised policy and tabletop decision log with owners and timestamps. Every legal conclusion needs a current official source and stated assumptions; report unresolved questions for the instructor/privacy specialist. No actual regulator notification is submitted. The exercise trains analysis/policy and does not certify full legal competence.

## Cleanup

Save only the synthetic submission. Close the files and remove draft duplicates if needed. No real personal data, sharing link or external notification should have been created.

## Learning paths and curriculum

**Paths:** Data security and recovery; GRC, risk and security management; Log analysis, detection and incident response. See the [learning-path overview](../../README.md#learning-paths).

- **H5 / Data Security 3 / goals 2**. [Curriculum source](https://cyber-otter-be5.notion.site/429b5effe0a880dabedfd659cfae4767).
  - 2: Lærlingen kan analysere og evaluere datasikkerhedsbrud og lovgivningsmæssige krav, herunder GDPR, HIPAA, bogføringsloven, og implementere relevante afbødnings(mitigerings) tiltag og politikker.

**Partial coverage:** Analyse synthetic breach evidence, assess GDPR/bookkeeping obligations and HIPAA applicability, and implement a tabletop decision record and response policy. No real notification or technical containment is performed. This is not certification of the complete objective.

## Sources and validation status

- [Datatilsynet: report a personal-data breach](https://www.datatilsynet.dk/sikkerhedsbrud/anmeld-sikkerhedsbrud)
- [GDPR: official legal text](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng)
- [HHS: covered entities and business associates](https://www.hhs.gov/hipaa/for-professionals/covered-entities/index.html)
- [Danish Business Authority: bookkeeping guidance](https://erhvervsstyrelsen.dk/vejledning-bogfoeringsloven)

Independently authored teaching material; source/version references were reviewed on 2026-12-13. Publication and automated asset checks are not a completed classroom lab. The Danish manual verification field starts at **Kontrolleret = Nej**; only the instructor changes it after verification.

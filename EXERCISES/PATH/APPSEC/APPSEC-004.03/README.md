# APPSEC-004.03 · Build a container SBOM and assess vulnerability findings

**Exercise code:** APPSEC-004.03 · **Difficulty:** 03 — Medium.

## Lab requirements

- An AppSrv01/VulnSrv Ubuntu guest with Docker and the exact training container image.
- Install Syft and Grype manually; prepare vulnerability feeds. A running target service and Wazuh are not required.

## CyberLab preparation

### Required components and network

Use one Docker-capable VulnSrv/AppSrv guest and one exact local training image (start/pull the chosen Juice Shop project if no image exists). Syft and Grype are manual tools: follow the upstream links below, select reviewed releases, verify release checksums and record `syft version` / `grype version`. Allow feed downloads and check free disk. Identify the local image ID/digest before scanning; do not scan a different registry tag by mistake. If tools/feed cannot be installed, do not claim a fresh scan from a saved report.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Requirements and preparation

Use a Docker-capable VulnSrv/AppSrv guest and the exact images from your lab's
Juice Shop/nginx/WAF project. Syft and Grype are optional manual tools, not
preinstalled CyberLab components. Choose reviewed releases, inspect upstream
installation instructions and verify published checksums before installation:
[Syft](https://github.com/anchore/syft), [Grype](https://github.com/anchore/grype).
Check `syft version` and `grype version`, and record them. Their vulnerability
database/downloads need internet access and disk space.

## Tasks

1. Record the running container image IDs and repository digests with Docker
   inspect. A mutable tag is not a reproducible version reference.
2. Generate an SBOM for one exact local image. With your verified Syft version,
   consult `syft --help`; typical usage is
   `syft docker:<image-id> -o cyclonedx-json > cyclonedx.json` and
   `syft docker:<image-id> -o spdx-json > spdx.json`. Confirm the tool's source
   resolves the intended local image, not a different registry tag.
3. Compare package/version/license information in the two formats. Find three
   representative components, and note anything the scanner cannot identify.
4. Use your reviewed Grype version to scan that image/SBOM. Record database age,
   scan time and target identity. Pick three findings with different severities.
5. For each, examine affected/fixed versions and the upstream advisory. Is the
   component reachable/used in this lab service? Separate presence, applicability
   and demonstrated exploitability. Severity alone is not your final priority.
6. Propose an updated image, evaluate compatibility and rescan a disposable copy.
   Do not replace the class's working stack just to remove a report finding.

## Evidence and cleanup

Deliver two SBOM files, a finding triage table, image/digest and tool/database
versions, plus one remediation/retest proposal. Keep exported reports and remove
only temporary images you explicitly created. Do not prune all Docker resources.

Source inspiration: [IU SBOM exercise](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-4/dag-2/opgaver.md).

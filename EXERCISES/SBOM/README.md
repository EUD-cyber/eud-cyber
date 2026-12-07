# Build a container SBOM and assess vulnerability findings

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

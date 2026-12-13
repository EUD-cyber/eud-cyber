# APPSEC-006.03 · Java dependency vulnerability triage

**Exercise code:** APPSEC-006.03 · **Difficulty:** 03 — Medium.

## Lab requirements

- Kali/Ubuntu workstation with a browser, archive tools and the supplied JAR/report.
- A fresh scan is optional and needs a compatible Java runtime, Dependency-Check and its feed/API setup.

## CyberLab preparation

### Required components and network

Kali or a browser/archive-reader workstation is sufficient; the JAR is input data and must NOT be executed. Download the exact JAR and saved HTML report from the linked IU folder, pin the source commit and record SHA-256 before opening. Use an archive listing and a browser that does not enable unexpected active content. A fresh Dependency-Check scan is optional and separately requires a reviewed tool, supported Java runtime and actual feed/API-key setup; no key or feed is supplied automatically.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

[Exercise library](../../../README.md)

## Purpose and preparation

Analyse IU's supplied Java dependency example and saved Dependency-Check report.
No extra VM or execution of the example JAR is required. Use Kali or a workstation
with an archive reader and browser. A fresh scan is an optional manual extension;
Dependency-Check, its supported Java runtime and vulnerability feeds are not
automatically installed in CyberLab.

Download the sample and report from the
[IU dependency example folder](https://github.com/alexandrainst/IU-kursus/tree/main/Kursus-2/dep-check-ex).
For reproducibility, select a reviewed upstream commit using GitHub's permalink
view, save both raw files and record their SHA-256 hashes. Preserve the JAR as
input data; do not start its classes. Open the saved HTML report without allowing
unexpected active content or remote dependencies.

```bash
# Run inside the directory containing the downloaded training files.
sha256sum keycloak-core-2.5.0.Final.jar dependency-check-report.html
unzip -l keycloak-core-2.5.0.Final.jar | head -40
```

## Tasks

1. Read the report's generation time, scanner/feed versions and dependency
   identification evidence. Compare package name/version with the JAR metadata.
2. Select three reported findings. For each, consult the linked vendor advisory:
   affected versions, preconditions, vulnerable functionality and fixed version.
   Record whether this artifact alone proves an exploitable deployed service.
3. Investigate one potential identification mismatch or insufficient-evidence
   case. Distinguish a false positive, a real vulnerable dependency with unknown
   reachability, and a confirmed applicable issue.
4. Propose an upgrade and compatibility test. Explain why modifying a scanner
   suppression file is not the same as fixing a dependency.
5. Optional: install a reviewed Dependency-Check release following
   [upstream instructions](https://dependency-check.github.io/DependencyCheck/).
   Verify its archive checksum, Java requirement and current feed/API-key setup.
   Scan only the sample directory. Record the exact command, tool/feed dates and
   compare the new report with the saved historical report. Protect API keys.
6. Compare this with the [container SBOM exercise](../APPSEC-004.03/README.md): package
   evidence, transitive dependencies, OS packages and scanner coverage differ.

## Evidence and cleanup

Submit artifact hashes, three finding assessments, source advisories and a
proposed remediation test. If a fresh scan was not run, label results as saved
report analysis. Remove temporary tooling/data as agreed; retain the sanitized
report and never commit API keys, feed caches or downloaded binaries to the lab.

Source inspiration: [IU dependency example](https://github.com/alexandrainst/IU-kursus/tree/main/Kursus-2/dep-check-ex)
and [Dependency-Check explanation](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-2/dependency-check/README.md).

# DEFSEC-002.04 · Optional Windows ASR / WMI

**Exercise code:** DEFSEC-002.04 · **Difficulty:** 04 — Medium / hard.

## Lab requirements

- First install a compatible Windows client or Windows Server VM in the lab; Windows is not installed by default.
- Prepare Defender/ASR support, local administrator access, a snapshot/recovery path and the ASR-WMI test script.

## CyberLab preparation

### Required components and network

This is a manual Windows add-on, NOT a Linux-only default-lab task. First install an isolated compatible Windows client/server VM in the lab; Windows is not installed by default. Prepare the endpoint with appropriate Defender/ASR capabilities, an administrator recovery path and a known revert point before students start. Download/review the linked ASR-WMI-Test.ps1 and inspect its requirements and Cleanup behavior. Check the actual Windows edition/build, Defender status and supported rule/audit settings. If that environment is unavailable, mark the practical task awaiting prerequisite; do not execute the script on your personal workstation.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

- **Optional Windows ASR/WMI:** the [ASR test script](../../../../INSTALLFILES/TESTFILES/ASR/ASR-WMI-Test.ps1)
  is separate material for a Windows add-on, not an installed Linux exercise.
  Review its requirements and `-Cleanup` option before running it.

# OFFSEC-002.04 · MrNobody scenarios

**Exercise code:** OFFSEC-002.04 · **Difficulty:** 04 — Medium / hard.

## Lab requirements

- MrNobody; the target VMs required by the selected scenario. OPNsense; OVS or SONiC with the required lab LANs.
- Prepare the scenario receiver/service. Add Wazuh with agents and/or Suricata only when that scenario compares their detections.

## CyberLab preparation

### Required components and network

Select the optional MrNobody VM and the target VMs required by your chosen scenario, plus OPNsense/GuacVM. Open its frontend, confirm the selected private target and scenario parameters, and use dry run where supported before RUN. Consult the preset and deployment guides below if missing; do not treat Master/Slave deployment or a scenario receiver as an independent detector. Wazuh/Suricata comparison additionally requires their actual collection/sensor preparation and one known baseline event. Stop repeating jobs after the agreed window.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

- **MrNobody:** use the frontend's Help and the [scenario guide](../../../../INSTALLFILES/docs/mrnobody-scenario-presets.md).
  Run a bounded technique, save its report and compare with independent Wazuh or
  Suricata evidence. The [Master/Slave guide](../../../../INSTALLFILES/docs/mrnobody-single-vm.md)
  explains deployment; [Detection Validation](../../../../INSTALLFILES/TESTFILES/ATTACKER-V2/docs/detection-validation.md)
  explains manual NDJSON imports. Receiver acknowledgements are not detections.

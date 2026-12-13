# OFFSEC-003.04 · Optional GVM / OpenVAS

**Exercise code:** OFFSEC-003.04 · **Difficulty:** 04 — Medium / hard.

## Lab requirements

- A disposable Kali VM/clone with manually installed GVM/OpenVAS; an assigned private target VM. OPNsense; OVS or SONiC with the required lab LANs.
- Provide sufficient resources and working scanner feeds. GVM/OpenVAS is not installed by default.

## CyberLab preparation

### Required components and network

GVM/OpenVAS is NOT a default CyberLab service. Allocate a disposable compatible Kali VM/clone, a private lab target, sufficient disk/RAM and working update/feed egress. Review the linked manual installer and upstream requirements before running it only in that guest. It changes packages/services; a VM snapshot is recovery convenience, not proof of backup. Finish setup and feed synchronization and prove a small authenticated-to-scanner scan can start before the exercise. If resources/feeds are unavailable, record the prerequisite as missing and use a supplied report only when the instructor explicitly changes the task scope.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

- **Optional GVM/OpenVAS:** the [manual installer](../../../../INSTALLFILES/DOCKERFILES/OPENVAS/install.sh)
  exists but is not a default installed service or a Compose stack. It changes
  guest packages/services and runs setup. Review it on a disposable compatible
  Kali VM before use; it is not part of this OT implementation's validation.

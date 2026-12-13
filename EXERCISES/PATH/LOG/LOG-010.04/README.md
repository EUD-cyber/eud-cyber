# LOG-010.04 · Wazuh file integrity monitoring

**Exercise code:** LOG-010.04 · **Difficulty:** 04 — Medium / hard.

## Lab requirements

- Wazuh; VulnSrv01 or OT-SRV01 (Ubuntu) with an enrolled agent and a dedicated test directory. OPNsense; OVS or SONiC with the required lab LANs.
- Configure FIM and the exercise rule manually. Have the prerequisite log-chain environment available for its readiness test.

## CyberLab preparation

### Required components and network

OPNsense, GuacVM, Wazuh, VulnSrv01 and Kali01 (or MrNobody for the stated client actions). Use data-network addresses for exercise traffic; Wazuh defaults to192.168.2.20 and VulnSrv01 to192.168.1.20. Preserve OOBM management.

### Setup before starting

Wait for VM first boot/cloud-init and actual Wazuh services to finish. On VulnSrv01 verify `systemctl is-active ssh` and manually install/enroll a compatible Wazuh agent using the current dashboard wizard and the agent guide linked below. Check `systemctl is-active wazuh-agent`. The lab installer does not automatically enroll student endpoints or activate student rules.

### Ready check and reset

Record UTC time on both hosts (`date -u`), generate one deliberate failed SSH login and locate it locally and in Wazuh with correct host/agent identity. A green agent alone is insufficient. ML additionally needs matching detector files/plugins and source events; FIM needs the dedicated monitored test directory. Stop generators and remove only your own test inputs/rules afterwards.

[Exercise library](../../../README.md)

## Purpose and preparation

Monitor a dedicated test directory on VulnSrv01 or OT-SRV01. Use an enrolled,
compatible Wazuh agent and complete the [log-chain exercise](../LOG-004.02/README.md)
first. File monitoring and custom alarm rules are student configuration, not
automatically installed exercise features. Keep the exercise away from the
running OT process and operating-system configuration.

Record the installed agent/manager versions and back up the agent configuration.
Identify its supported file-integrity input and the actual event destination in
this Wazuh version. Use the matching version's configuration reference: an old
4.x `syscheck` example is not evidence that a 5.x input is configured correctly.
Do not treat a file-integrity configuration as a text-log `localfile` input.

On the monitored Ubuntu guest, prepare harmless files:

```bash
mkdir -p ~/cyberlab-fim
printf 'original\n' > ~/cyberlab-fim/sample.txt
date -u
```

## Tasks

1. Configure monitoring for the absolute path of this directory only. Record
   scan interval or real-time mode, exclusions and baseline behavior. Validate
   configuration before restarting the agent; inspect its runtime log afterward.
2. Wait for the initial inventory to complete. Modify `sample.txt`, create
   `added.txt`, and delete `added.txt`, recording UTC time for each operation.
   Leave time for the configured collection mode between actions.
3. Find the resulting events. Record file path, operation, agent identity and
   available before/after hashes. Explain whether file contents are collected.
4. Repeat an unchanged write and a permission change. Compare observations;
   distinguish unsupported attributes from an ingestion failure.
5. Write your own narrowly scoped detection for an observed operation in the
   test directory, using the installed manager's supported rule/decoder workflow.
   Test it with a new event and an unrelated-path negative case. Record the
   actual rule match; collection alone does not prove a custom alert fired.

## Evidence and cleanup

Submit the configuration diff, five event cases, actual fields, collection
latency and your rule's positive/negative results. Explain missing events before
claiming a detection. Restore the original monitoring/rule configuration, validate
it, restart only affected services and remove your test directory after saving
evidence. Do not remove the enrolled agent or another student's rules.

Source inspiration: [IU Wazuh introduction](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-3/dag-1-session-2/intro.md).
Version references: [Wazuh documentation](https://documentation.wazuh.com/).

# OT-007.05 · Visual OT process, interruptions and student-built detection

**Exercise code:** OT-007.05 · **Difficulty:** 05 — Hard.

## Lab requirements

- OT-SRV01 on LAN3; AppSrv01 on LAN2; Kali/GuacVM browser client. OPNsense; OVS or SONiC with the required lab LANs.
- Prepare the OPNsense LAN3 gateway and Docker/Compose. Start this exercise’s OT projects manually; see its setup below.
- OT process/HMI project plus Wazuh and an enrolled agent/log input for detection.

## CyberLab preparation

### Required components and network

Select OT-SRV01 on LAN3/OT (default192.168.3.20), AppSrv01 on LAN2 (192.168.2.25), OPNsense and a browser client. Single OT-SRV01 does not add LAN3 to an existing firewall: prepare OPNsense LAN3/gateway first and verify routing. SONiC uses VLAN300; OVS needs the separate LAN3 bridge. Use data IPs, not OOBM. Fresh hosts prepare `/opt/ot-lab/` files but do not start OT containers. If files are absent, follow the role-specific `ot_assets.py --role ot` / `--role app` download steps in the OT-LAB guide; do not run both host roles blindly. Verify Docker/Compose and `python3 /opt/ot-lab/OT-PROCESS/client.py --help`. Start the tank on OT-SRV01 with `cd /opt/ot-lab/OT-WATER-TANK` and `sudo docker compose up -d --build` (cooling uses OT-COOLING/TCP1502). On AppSrv01 start `/opt/ot-lab/OT-HMI` manually with `sudo docker compose up -d --build` and check `ps`/logs. Open OT-HMI1882 and complete Wazuh agent/log-source setup separately before the detection part; no decoders or alert rules are supplied. Before continuing, run a real Modbus read from AppSrv01 and observe changing values. Stop your test stacks with `docker compose down` in their own folders afterwards; do not delete shared volumes.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Preparation

Use OT-SRV01 (LAN3) and AppSrv01 (LAN2). Follow
[OT-HMI setup](../../../../INSTALLFILES/DOCKERFILES/OT-HMI/README.md): start the tank or
cooling simulator explicitly, then the read-only OT-HMI project on AppSrv01.
Open `http://192.168.2.25:1882` in a reachable lab browser. No extra VM, OpenPLC
project or preconfigured FUXA dashboard is required.

## Part A — establish normal operation

1. Select the started process. Record value, target, actuator, mode, enabled
   state and tick. Watch level/temperature and pump/cooler animation.
2. Read the same process using the shared Python client. Compare observations
   from independent Modbus connections, allowing for sampling delay.
3. Capture the AppSrv/OT port. Identify TCP502 (tank) or1502 (cooling) and its
   route across OPNsense. Keep process traffic on LAN addresses, not OOBM.

## Part B — distinguish four kinds of change

1. Change target register2 within its documented range. Then change automatic
   register5 and actuator register3 for manual control. Observe changes in the
   process, GUI, Modbus capture and JSON logs. A change alone is not proof of a hack.
2. Set enabled register4 to0. The GUI should report STOPPED; outlet/heat load can
   still change the simulated process. Restore register4 to1 and automatic mode.
3. Stop only the selected simulator container. The GUI should become OFFLINE
   after a read failure. It must not pretend to know the current process value
   or show a proven physical stop. Restart the simulator and note its state reset.
4. Briefly block the AppSrv→OT process port with a reversible lab firewall rule.
   Does the GUI distinguish this from a container stop? What extra host evidence
   do you need? Remove the temporary rule afterwards.
5. Stop the observer itself. Distinguish observer/browser unavailability from a
   failed PLC. Explain why monitoring needs an independent observation point.

## Part C — build the Wazuh detection yourself

No Wazuh rules, decoders, enrollment or active response are installed for this
exercise. You must develop and validate the detection.

1. Inspect simulator `modbus_write` and HMI `process_change`, `process_status`
   and `observer_heartbeat` JSON records using `docker compose logs`.
2. Identify the actual persistent Docker/system log source and format. Configure
   a compatible Wazuh agent input and prove that one known event arrives.
3. Design your own rules for a target/mode change, stopped/offline state and
   recovery. Decide severity using context; do not label every write an attack.
4. Design an independent check for a missing heartbeat. A stopped service cannot
   reliably emit a final failure log. Define the expected interval and timeout.
5. Test normal operation, planned maintenance, controlled manipulation and
   interrupted telemetry. Document matches, non-matches, false positives and
   missing evidence. Compare simple rules with the existing SSH ML exercise;
   these are different detection methods.

## Deliverables and finish

Submit screenshots/packet evidence, a four-case timeline, collected raw events,
your own rule/input configuration, a test matrix and limitations. Cite which
observation proves a process change versus only loss of visibility. Restore
firewall/control settings and stop HMI/simulators with Compose down. Rules and
agent changes created for class should be documented and reverted when required.

The software is a synthetic teaching process, not a physical safety system.

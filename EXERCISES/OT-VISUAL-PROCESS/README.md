# Visual OT process, interruptions and student-built detection

## Preparation

Use OT-SRV01 (LAN3) and AppSrv01 (LAN2). Follow
[OT-HMI setup](../../INSTALLFILES/DOCKERFILES/OT-HMI/README.md): start the tank or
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

# OT-002.03 · Cooling loop: manual control, load and alarms

**Exercise code:** OT-002.03 · **Difficulty:** 03 — Medium.

## Lab requirements

- OT-SRV01 on LAN3; AppSrv01 on LAN2; Kali/GuacVM browser client. OPNsense; OVS or SONiC with the required lab LANs.
- Prepare the OPNsense LAN3 gateway and Docker/Compose. Start this exercise’s OT projects manually; see its setup below.
- Cooling simulator and Modbus client.

## CyberLab preparation

### Required components and network

Select OT-SRV01 on LAN3/OT (default192.168.3.20), AppSrv01 on LAN2 (192.168.2.25), OPNsense and a browser client. Single OT-SRV01 does not add LAN3 to an existing firewall: prepare OPNsense LAN3/gateway first and verify routing. SONiC uses VLAN300; OVS needs the separate LAN3 bridge. Use data IPs, not OOBM. Fresh hosts prepare `/opt/ot-lab/` files but do not start OT containers. If files are absent, follow the role-specific `ot_assets.py --role ot` / `--role app` download steps in the OT-LAB guide; do not run both host roles blindly. Verify Docker/Compose and `python3 /opt/ot-lab/OT-PROCESS/client.py --help`. Start the tank on OT-SRV01 with `cd /opt/ot-lab/OT-WATER-TANK` and `sudo docker compose up -d --build` (cooling uses OT-COOLING/TCP1502). Before continuing, run a real Modbus read from AppSrv01 and observe changing values. Stop your test stacks with `docker compose down` in their own folders afterwards; do not delete shared volumes.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Purpose and preparation

Compare automatic and manual process control, and observe a second Modbus
endpoint. Use the same OT-SRV01/AppSrv01 network as the
[tank exercise](../OT-001.02/README.md). Fetch the files first if needed,
following the [download guide](../../../../INSTALLFILES/DOCKERFILES/OT-LAB/README.md).
Read the [cooling setup](../../../../INSTALLFILES/DOCKERFILES/OT-COOLING/README.md)
and [register map](../../../../INSTALLFILES/DOCKERFILES/OT-PROCESS/README.md).

On OT-SRV01:

```bash
cd /opt/ot-lab/OT-COOLING
sudo docker compose up -d --build
```

## Tasks

1. From AppSrv01 read TCP1502 repeatedly. Register1 is temperature in tenths of
   Celsius. Compare it with target register2; initial target is22 Celsius.
2. Set the target to30 Celsius, observe the cooler percentage and temperature.
3. Set automatic register5 to0 and actuator register3 to0. Increase heat-load
   register6 to100. Observe whether temperature crosses40 Celsius and alarm7
   becomes1. Restore automatic mode and reduce the load to20.
4. Capture TCP1502. Use **Analyze → Decode As → Modbus/TCP** if needed.
   Compare the requests with the tank on TCP502. What distinguishes these two
   processes if the same IP address hosts them?

```bash
python3 /opt/ot-lab/OT-PROCESS/client.py --host 192.168.3.20 --port 1502
python3 /opt/ot-lab/OT-PROCESS/client.py --host 192.168.3.20 --port 1502 --write 2 300
```

Use the same `--write ADDRESS VALUE` syntax for the remaining controls. Changes
are confined to a synthetic simulator; they do not represent real safety logic.

## Evidence and finish

Record a time series or screenshots of value/target/actuator/alarm, plus one
decoded read/write packet. Explain why an enabled process can still have an
alarm and why network availability alone does not prove a healthy process.
Stop on OT-SRV01 with `sudo docker compose down` in OT-COOLING. Restart resets
all process state; neither simulator starts automatically after a VM reboot.

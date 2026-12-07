# Cooling loop: manual control, load and alarms

## Purpose and preparation

Compare automatic and manual process control, and observe a second Modbus
endpoint. Use the same OT-SRV01/AppSrv01 network as the
[tank exercise](../OT-WATER-TANK/README.md). Fetch the files first if needed,
following the [download guide](../../INSTALLFILES/DOCKERFILES/OT-LAB/README.md).
Read the [cooling setup](../../INSTALLFILES/DOCKERFILES/OT-COOLING/README.md)
and [register map](../../INSTALLFILES/DOCKERFILES/OT-PROCESS/README.md).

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

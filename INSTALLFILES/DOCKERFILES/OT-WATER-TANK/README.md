# Water tank — Modbus process exercise

Run on OT-SRV01. This synthetic tank has a pump, an outlet and automatic level
control. It starts at 50%, with target 60% and outlet disturbance 20. It is a
teaching simulator, not a PLC program or physical tank model.

```bash
cd /opt/ot-lab/OT-WATER-TANK
sudo docker compose config --quiet
sudo docker compose up -d --build
sudo docker compose logs --tail 20
```

Default endpoint: `192.168.3.20:502`, unit 1. See
[the register map and Python client](../OT-PROCESS/README.md). From AppSrv01,
read it, change register 2 to 700 (70%), then observe the value and packets.
Set register 5 to 0 for manual control and write register 3 to change the pump.
Restore automatic mode or recreate the container to reset the exercise.

Optional telemetry to AppSrv01's started MQTT broker:

```bash
sudo env MQTT_HOST=192.168.2.25 docker compose up -d --build
```

Topic: `cyberlab/ot/water-tank`. Override `OT_BIND_IP`, `WATER_PORT`,
`MQTT_HOST` and `MQTT_PORT` as needed. Empty MQTT_HOST disables publishing.
Stop with `sudo docker compose down`. No automatic restart and no persistent
process data. Initial build requires internet access; the sibling OT-PROCESS
folder is required. Memory limit 128 MiB / CPU limit 0.5.

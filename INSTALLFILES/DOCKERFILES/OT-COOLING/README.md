# Cooling loop — Modbus process exercise

Run on OT-SRV01. This synthetic temperature loop approaches ambient temperature
with an added heat load; an automatic or manually controlled cooler removes heat.
It starts at 25 Celsius with target 22 Celsius. It is a simplified teaching
simulation, not a physical thermal model or an OpenPLC program.

```bash
cd /opt/ot-lab/OT-COOLING
sudo docker compose up -d --build
python3 ../OT-PROCESS/client.py --host 192.168.3.20 --port 1502
```

From AppSrv01 use the same client to cross the firewall. Default endpoint is
`192.168.3.20:1502`, unit 1. Set target register 2 to 300 for 30 Celsius; observe
changes in register 1. Set automatic register 5 to zero, actuator register 3 to
zero and heat load register 6 to 100 to demonstrate rising temperature/alarm.
See [register meanings and limits](../OT-PROCESS/README.md). Decode TCP 1502 as
Modbus/TCP in Wireshark if it is not recognized automatically.

Optional JSON telemetry: start with
`sudo env MQTT_HOST=192.168.2.25 docker compose up -d --build` after starting the
AppSrv MQTT broker. Topic `cyberlab/ot/cooling`. Override `OT_BIND_IP`,
`COOLING_PORT`, `MQTT_HOST` and `MQTT_PORT` as needed. Memory128 MiB / CPU0.5.
Stop with `sudo docker compose down`. Restart resets process state; no service
starts automatically after VM boot. Requires the sibling OT-PROCESS folder.

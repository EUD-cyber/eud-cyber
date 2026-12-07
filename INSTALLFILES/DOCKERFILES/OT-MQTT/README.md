# MQTT broker — IT/OT telemetry

Run this Eclipse Mosquitto broker on AppSrv01 to receive simulator telemetry
from LAN3. It deliberately allows anonymous, unencrypted MQTT inside the lab;
do not expose it to external networks. It stores no retained session database.

```bash
cd /opt/ot-lab/OT-MQTT
sudo docker compose up -d
sudo docker compose exec mqtt mosquitto_sub -h 127.0.0.1 -t 'cyberlab/ot/#' -v
```

Then start a tank/cooling simulator on OT-SRV01 with
`sudo env MQTT_HOST=192.168.2.25 docker compose up -d --build` in its folder.
JSON messages should appear once per second. Inspect LAN3 → OPNsense → LAN2
traffic with Wireshark filter `mqtt || tcp.port == 1883`. Node-RED on AppSrv01
can subscribe with its built-in MQTT input and Debug node; those local messages
do not cross the VM's physical data interface again.

Default endpoint `192.168.2.25:1883`. Overrides `IT_BIND_IP`, `MQTT_PORT`.
Configuration is the sibling `mosquitto.conf`, mounted read-only. Stop with
`sudo docker compose down`; no auto restart. Memory128 MiB / CPU0.5.
The official image is pinned. See
[Mosquitto](https://mosquitto.org/) and [official image](https://hub.docker.com/_/eclipse-mosquitto).

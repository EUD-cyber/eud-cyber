# Node-RED — optional telemetry flows

Run on AppSrv01. Node-RED supplies a browser flow editor, initially empty, for
processing MQTT telemetry or building your own integrations. No Modbus node or
dashboard add-on is installed automatically.

```bash
cd /opt/ot-lab/OT-NODERED
sudo docker compose up -d
sudo docker compose logs --tail 30
```

Open `http://192.168.2.25:1880`. Start the OT-MQTT broker, then a simulator with
MQTT_HOST set as described in its README. Add a built-in **mqtt in** node:
server `192.168.2.25`, port1883, topic `cyberlab/ot/#`; wire it to a **json** node
and then a **debug** node. Deploy and inspect incoming process values. MQTT uses
the host's published LAN address, not `localhost` inside the Node-RED container.
Use the shared Python client from the AppSrv shell for Modbus control; install
and review additional nodes separately if the exercise needs them.

Overrides `IT_BIND_IP`, `NODERED_PORT`. The editor is an unauthenticated lab
service by default. Flows are retained in a named volume on `/data`; stop with
`sudo docker compose down`. `down --volumes` permanently removes saved flows.
No auto restart. Limit512 MiB / CPU1. Official image pinned by digest.
See [Node-RED Docker guide](https://nodered.org/docs/getting-started/docker).

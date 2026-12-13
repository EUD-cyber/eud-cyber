# OT-004.03 · Publish OT telemetry to an IT MQTT broker

**Exercise code:** OT-004.03 · **Difficulty:** 03 — Medium.

## Lab requirements

- OT-SRV01 on LAN3; AppSrv01 on LAN2; Kali/GuacVM browser client. OPNsense; OVS or SONiC with the required lab LANs.
- Prepare the OPNsense LAN3 gateway and Docker/Compose. Start this exercise’s OT projects manually; see its setup below.
- Simulator plus MQTT broker/tools on AppSrv01.

## CyberLab preparation

### Required components and network

Select OT-SRV01 on LAN3/OT (default192.168.3.20), AppSrv01 on LAN2 (192.168.2.25), OPNsense and a browser client. Single OT-SRV01 does not add LAN3 to an existing firewall: prepare OPNsense LAN3/gateway first and verify routing. SONiC uses VLAN300; OVS needs the separate LAN3 bridge. Use data IPs, not OOBM. Fresh hosts prepare `/opt/ot-lab/` files but do not start OT containers. If files are absent, follow the role-specific `ot_assets.py --role ot` / `--role app` download steps in the OT-LAB guide; do not run both host roles blindly. Verify Docker/Compose and `python3 /opt/ot-lab/OT-PROCESS/client.py --help`. Start the tank on OT-SRV01 with `cd /opt/ot-lab/OT-WATER-TANK` and `sudo docker compose up -d --build` (cooling uses OT-COOLING/TCP1502). On AppSrv01 start `/opt/ot-lab/OT-MQTT` manually with `sudo docker compose up -d --build` and check `ps`/logs. Start OT-MQTT on AppSrv01, then restart only your test simulator with `sudo env MQTT_HOST=192.168.2.25 docker compose up -d --build` in its folder. Prove messages on TCP1883; Node-RED1880 has no prebuilt flow. Before continuing, run a real Modbus read from AppSrv01 and observe changing values. Stop your test stacks with `docker compose down` in their own folders afterwards; do not delete shared volumes.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Purpose and preparation

Compare Modbus request/response with publish/subscribe telemetry. Use OT-SRV01
and AppSrv01 with the [exercise files downloaded](../../../../INSTALLFILES/DOCKERFILES/OT-LAB/README.md).
Read the [broker guide](../../../../INSTALLFILES/DOCKERFILES/OT-MQTT/README.md).

On AppSrv01:

```bash
cd /opt/ot-lab/OT-MQTT
sudo docker compose up -d
sudo docker compose exec mqtt mosquitto_sub -h 127.0.0.1 -t 'cyberlab/ot/#' -v
```

On OT-SRV01, in a second terminal:

```bash
cd /opt/ot-lab/OT-WATER-TANK
sudo env MQTT_HOST=192.168.2.25 docker compose up -d --build
```

## Tasks

1. Read the topic and JSON fields arriving once per second. Identify publisher,
   broker and subscriber. Explain the effect of subscribing to `cyberlab/ot/#`.
2. Change the tank target using the Python Modbus client. Compare the Modbus
   write with the following MQTT messages. MQTT is telemetry-only here; posting
   a target value to a topic does not control the simulator.
3. Capture `mqtt || tcp.port == 1883` on the OT/AppSrv port. Locate CONNECT,
   PUBLISH and visible process data. Explain the lack of encryption/authentication
   in this deliberately simple broker configuration.
4. Stop the broker, leave the simulator running briefly, then restart it.
   Observe reconnection. QoS0 and no retain mean missed samples are not replayed.
5. Optionally add the cooling publisher; compare its topic and units.

## Evidence and finish

Provide a publisher/broker/subscriber diagram, one JSON sample and a decoded
packet. Propose a production-oriented improvement (TLS, identities or topic
ACLs), without applying it to unrelated lab services. Stop publishers and broker
with `sudo docker compose down` in each folder. Check the simulator is also
stopped: stopping the subscription terminal only stops that client.
Continue with [Node-RED](../OT-005.04/README.md).

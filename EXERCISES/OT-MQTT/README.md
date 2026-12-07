# Publish OT telemetry to an IT MQTT broker

## Purpose and preparation

Compare Modbus request/response with publish/subscribe telemetry. Use OT-SRV01
and AppSrv01 with the [exercise files downloaded](../../INSTALLFILES/DOCKERFILES/OT-LAB/README.md).
Read the [broker guide](../../INSTALLFILES/DOCKERFILES/OT-MQTT/README.md).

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
Continue with [Node-RED](../OT-NODERED/README.md).

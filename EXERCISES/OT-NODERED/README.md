# Inspect telemetry with Node-RED

## Purpose and preparation

Build an explicit flow rather than starting a preconfigured application.
Complete the [MQTT exercise](../OT-MQTT/README.md) and leave its broker and
simulator running. See [Node-RED setup](../../INSTALLFILES/DOCKERFILES/OT-NODERED/README.md).
On AppSrv01:

```bash
cd /opt/ot-lab/OT-NODERED
sudo docker compose up -d
```

Open `http://192.168.2.25:1880`. The editor is initially empty; no palette add-ons
are needed for this exercise.

## Tasks

1. Add **mqtt in**, **json**, **switch**, and two **debug** nodes. Configure
   the broker as `192.168.2.25:1883`, topic `cyberlab/ot/#`.
2. Wire mqtt in → json → switch. Test `msg.payload.alarm`: route value1 to
   one Debug node and value0 to the other. Label the nodes clearly, then Deploy.
3. Change a simulator target and observe payload.value/target/actuator. Use the
   tank's manual mode to reach an alarm, then restore automatic control.
4. Export the flow JSON as your deliverable. Restart the Node-RED container and
   confirm the named data volume retains the deployed flow.
5. Explain why a dashboard/flow seeing no alarm is not proof of no incident:
   consider stale data, a disconnected broker and an incorrect topic filter.

## Evidence and finish

Submit the flow export, a normal/alarm example and a short explanation of units.
Node-RED and the broker share AppSrv01, so that part of the traffic is local;
the OT publisher crosses network zones. Stop Node-RED, simulator and broker
with `sudo docker compose down` in each folder. Saved flows persist; only use
`down --volumes` when deliberately deleting this exercise's flow data.

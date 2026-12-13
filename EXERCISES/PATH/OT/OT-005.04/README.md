# OT-005.04 · Inspect telemetry with Node-RED

**Exercise code:** OT-005.04 · **Difficulty:** 04 — Medium / hard.

## Lab requirements

- OT-SRV01 on LAN3; AppSrv01 on LAN2; Kali/GuacVM browser client. OPNsense; OVS or SONiC with the required lab LANs.
- Prepare the OPNsense LAN3 gateway and Docker/Compose. Start this exercise’s OT projects manually; see its setup below.
- Simulator, MQTT broker and Node-RED on AppSrv01.

## CyberLab preparation

### Required components and network

Select OT-SRV01 on LAN3/OT (default192.168.3.20), AppSrv01 on LAN2 (192.168.2.25), OPNsense and a browser client. Single OT-SRV01 does not add LAN3 to an existing firewall: prepare OPNsense LAN3/gateway first and verify routing. SONiC uses VLAN300; OVS needs the separate LAN3 bridge. Use data IPs, not OOBM. Fresh hosts prepare `/opt/ot-lab/` files but do not start OT containers. If files are absent, follow the role-specific `ot_assets.py --role ot` / `--role app` download steps in the OT-LAB guide; do not run both host roles blindly. Verify Docker/Compose and `python3 /opt/ot-lab/OT-PROCESS/client.py --help`. Start the tank on OT-SRV01 with `cd /opt/ot-lab/OT-WATER-TANK` and `sudo docker compose up -d --build` (cooling uses OT-COOLING/TCP1502). On AppSrv01 start `/opt/ot-lab/OT-NODERED` manually with `sudo docker compose up -d --build` and check `ps`/logs. Start OT-MQTT on AppSrv01, then restart only your test simulator with `sudo env MQTT_HOST=192.168.2.25 docker compose up -d --build` in its folder. Prove messages on TCP1883; Node-RED1880 has no prebuilt flow. Before continuing, run a real Modbus read from AppSrv01 and observe changing values. Stop your test stacks with `docker compose down` in their own folders afterwards; do not delete shared volumes.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Purpose and preparation

Build an explicit flow rather than starting a preconfigured application.
Complete the [MQTT exercise](../OT-004.03/README.md) and leave its broker and
simulator running. See [Node-RED setup](../../../../INSTALLFILES/DOCKERFILES/OT-NODERED/README.md).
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

# OT-006.05 · Explore a programmable OpenPLC runtime

**Exercise code:** OT-006.05 · **Difficulty:** 05 — Hard.

## Lab requirements

- OT-SRV01 on LAN3; AppSrv01 on LAN2; Kali/GuacVM browser client. OPNsense; OVS or SONiC with the required lab LANs.
- Prepare the OPNsense LAN3 gateway and Docker/Compose. Start this exercise’s OT projects manually; see its setup below.
- OpenPLC project/runtime on OT-SRV01 plus a compatible Editor and student-built project.

## CyberLab preparation

### Required components and network

Select OT-SRV01 on LAN3/OT (default192.168.3.20), AppSrv01 on LAN2 (192.168.2.25), OPNsense and a browser client. Single OT-SRV01 does not add LAN3 to an existing firewall: prepare OPNsense LAN3/gateway first and verify routing. SONiC uses VLAN300; OVS needs the separate LAN3 bridge. Use data IPs, not OOBM. Fresh hosts prepare `/opt/ot-lab/` files but do not start OT containers. If files are absent, follow the role-specific `ot_assets.py --role ot` / `--role app` download steps in the OT-LAB guide; do not run both host roles blindly. Verify Docker/Compose and `python3 /opt/ot-lab/OT-PROCESS/client.py --help`. Start the tank on OT-SRV01 with `cd /opt/ot-lab/OT-WATER-TANK` and `sudo docker compose up -d --build` (cooling uses OT-COOLING/TCP1502). For OpenPLC, start its separate OT-OPENPLC project on OT-SRV01 and prepare a version-compatible Editor and your own harmless PLC project. Editor API8443 and optional project Modbus5020 must be verified; the synthetic tank is NOT a ready-made PLC project. Before continuing, run a real Modbus read from AppSrv01 and observe changing values. Stop your test stacks with `docker compose down` in their own folders afterwards; do not delete shared volumes.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Scope and preparation

This is an extension exercise requiring a compatible desktop OpenPLC Editor
and a student/instructor-supplied PLC project. CyberLab prepares the official
runtime Compose file; it does not supply a tested PLC program, plugin setup or
an old browser editor. Start with the ready-to-run
[tank simulator](../OT-001.02/README.md) if you need an immediate demo.

Read [runtime setup and upstream links](../../../../INSTALLFILES/DOCKERFILES/OT-OPENPLC/README.md).
On OT-SRV01:

```bash
cd /opt/ot-lab/OT-OPENPLC
sudo docker compose up -d
curl -k https://192.168.3.20:8443/api/version
sudo docker compose logs --tail 50
```

## Investigation tasks

1. Identify the runtime version, Editor API endpoint and persistence volume.
   Explain why opening8443 does not show the old OpenPLC browser editor.
2. Follow the upstream documentation to connect a compatible Editor and deploy
   a minimal counter or logic project. Record the Editor/runtime versions and
   project source so another student can reproduce the deployment.
3. If you configure a Modbus plugin listening on container502, access it through
   `192.168.3.20:5020`. Document your own register map; the tank simulator's
   register map does not apply to this independent runtime.
4. Capture and compare runtime HTTPS management with Modbus process traffic.
   What is visible in each? Separate proof of API readiness from proof that your
   PLC program and I/O operate correctly.

## Evidence and finish

Deliver the project, deployment steps, register mapping where applicable and a
packet observation. Instructors should validate the project before treating it
as a repeatable PLC exercise. Stop with `sudo docker compose down`; runtime
data persists. `down --volumes` deletes this project's saved runtime data.

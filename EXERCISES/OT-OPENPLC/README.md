# Explore a programmable OpenPLC runtime

## Scope and preparation

This is an extension exercise requiring a compatible desktop OpenPLC Editor
and a student/instructor-supplied PLC project. CyberLab prepares the official
runtime Compose file; it does not supply a tested PLC program, plugin setup or
an old browser editor. Start with the ready-to-run
[tank simulator](../OT-WATER-TANK/README.md) if you need an immediate demo.

Read [runtime setup and upstream links](../../INSTALLFILES/DOCKERFILES/OT-OPENPLC/README.md).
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

# OT process observatory — ready-made visual demo

A read-only browser display on **AppSrv01** observes the tank/cooling simulators
on **OT-SRV01** over Modbus TCP. It shows level/temperature, target, actuator,
automatic/manual mode, alarm and heartbeat. Pump/flow animation follows actual
observed output. This is separate from the optional FUXA exercise, where students
build their own HMI. No OpenPLC project is required by this demo.

## Start manually

Fetch/update the [OT files](../OT-LAB/README.md#existing-vms--manual-download) with
role `ot` on OT-SRV01 and role `app` on AppSrv01. The sibling OT-PROCESS folder
must be present. No image or container starts during VM provisioning.

On OT-SRV01:

```bash
cd /opt/ot-lab/OT-WATER-TANK
sudo docker compose up -d --build
# Optional second process:
cd /opt/ot-lab/OT-COOLING
sudo docker compose up -d --build
```

On AppSrv01:

```bash
cd /opt/ot-lab/OT-HMI
sudo docker compose up -d --build
sudo docker compose logs --tail 30
```

Open `http://192.168.2.25:1882` in a reachable lab browser. This release does not
create a new Guacamole connection or modify forwarding/firewall rules. Use Kali
VNC's browser or add a normal HTTP connection if needed. The process selector
switches tank/cooling; an unstarted process correctly appears offline.

## Meaning of the display

- RUNNING: Modbus responds and the simulation tick advances; it does not mean
  every physical process variable is healthy. A process alarm can be active.
- STOPPED: the enabled register is zero. The actuator stops; the simplified
  process can still change due to outlet/heat load.
- STALE: replies arrive but the tick has not advanced for at least five seconds,
  or the observer has not produced a fresh sample for at least eight seconds.
- OFFLINE: the process cannot be read. Values are labelled as last observations;
  animation stops and the real process state is unknown, not assumed stopped.
- OBSERVER UNAVAILABLE: the browser cannot reach the HMI service. This does not
  establish whether OT-SRV01 is running. Modbus reads time out after five seconds.

The cooling diagram uses fluid height as a temperature gauge (0–80 Celsius),
not an actual tank level. Reduced-motion browser preferences disable animation.
The display cannot write controls; change them through the documented
[Modbus client/register map](../OT-PROCESS/README.md).

## Logs and student-built detection

The simulator logs JSON `modbus_write` events with UTC timestamp, register,
previous/new values and source address as seen by the container (NAT may apply).
The independent AppSrv observer logs `process_status`, `process_change`, and a
30-second `observer_heartbeat`, including loss/recovery of process connectivity.
Use `sudo docker compose logs --timestamps` in the relevant project. Inspect
the actual Docker log location/format if collecting files with an agent; do not
assume Compose console output is already ingested into Wazuh.

**No Wazuh agent enrollment, decoders, alert rules or active response is added.**
Students configure collection, develop/test rules and compare normal and changed
behavior. A write, a stop or a missing heartbeat is evidence, not proof of a hack.
Stopping the observer host itself requires a separate monitoring point; it cannot
report its own failure reliably. See the [visual process/detection exercise](../../../EXERCISES/OT-VISUAL-PROCESS/README.md).

## Configuration and cleanup

Compose overrides: `IT_BIND_IP` (default192.168.2.25), `HMI_PORT` (1882), `OT_HOST`
(192.168.3.20), `WATER_PORT` (502), `COOLING_PORT` (1502). Browser input cannot
select arbitrary network targets. For a same-host test, set OT_HOST to that
host's data IP; the default architecture deliberately crosses LAN2/LAN3.

The HMI runs as non-root with read-only filesystem, 128 MiB / 0.5 CPU limit and
no host networking or Docker socket. Logs rotate; process samples/events are
memory-only. Stop with `sudo docker compose down`. Stop simulator projects
separately. All use `restart: "no"`; nothing starts automatically after reboot.

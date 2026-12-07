# Shared process simulator and Modbus client

This folder supplies the image used by OT-WATER-TANK and OT-COOLING. Start those
Compose projects, not this folder. It implements a small teaching process and
Modbus TCP unit 1, functions 03/04/06/16. Addresses are zero-based. It is not a
complete Modbus implementation or an OpenPLC runtime.

The standard-library client needs only Python 3 and runs on AppSrv01:

```bash
python3 /opt/ot-lab/OT-PROCESS/client.py --host 192.168.3.20
python3 /opt/ot-lab/OT-PROCESS/client.py --host 192.168.3.20 --write 2 700
# Cooling instead of tank:
python3 /opt/ot-lab/OT-PROCESS/client.py --host 192.168.3.20 --port 1502
```

| Address | Meaning | Access / units |
|---|---|---|
| 0 | Simulation tick | Read; rolls over at 65536 |
| 1 | Process value | Read; tank tenths of percent, cooling tenths of Celsius |
| 2 | Target | Read/write; tank 0–1000, cooling 0–800 |
| 3 | Actuator | Read/write 0–100%; overwritten while automatic control is enabled |
| 4 | Enabled | Read/write 0/1; disabling sets actuator to zero, disturbance continues |
| 5 | Automatic | Read/write 0/1; zero enables manual actuator control |
| 6 | Disturbance | Read/write 0–100; tank outlet or cooling heat load |
| 7 | Alarm | Read 0/1; tank below 5% or above 95%; cooling above 40 Celsius |
| 8 | Model | Read; 1 = tank, 2 = cooling |
| 9 | Successful read requests | Read; rollover counter |

The image runs as UID10001 on container port 1502 with read-only filesystem.
The process updates once a second; all state is memory-only. Restart resets
registers. MQTT is optional, emits JSON once a second to `cyberlab/ot/<model>`,
QoS0 without retain, and does not accept control messages. Write requests are
logged as JSON to container stdout. Invalid and read-only writes are rejected.

The shared Dockerfile pins Python and checks the downloaded Paho MQTT package
hash. Upstream MQTT client: [Eclipse Paho](https://github.com/eclipse-paho/paho.mqtt.python).

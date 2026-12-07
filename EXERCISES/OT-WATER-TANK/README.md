# Observe and control a water tank with Modbus TCP

## Purpose

Read a simulated process, change its target and explain the relationship between
network commands and process behavior. This is a safe software simulation, not
an industrial controller or a complete model of a physical tank.

## Preparation

Use OT-SRV01 on LAN3 (`192.168.3.20`) and AppSrv01 on LAN2 (`192.168.2.25`).
Docker/Compose and the exercise files must be present. Existing VMs can fetch
the files using the [OT download guide](../../INSTALLFILES/DOCKERFILES/OT-LAB/README.md#existing-vms--manual-download).
Review [tank setup](../../INSTALLFILES/DOCKERFILES/OT-WATER-TANK/README.md)
and the [register map](../../INSTALLFILES/DOCKERFILES/OT-PROCESS/README.md).
Start the tank on OT-SRV01:

```bash
cd /opt/ot-lab/OT-WATER-TANK
sudo docker compose up -d --build
```

## Tasks

1. On AppSrv01 run the command below several times. Identify the current value,
   target, pump percentage, automatic mode and alarm. Values are tenths of percent.
2. Capture the AppSrv or OT port with CyberLab Wireshark. Display `modbus` or
   `tcp.port == 502`. Identify client, server, unit ID and read function.
3. Change the target to 70%, then repeat reads. Explain why the value changes
   gradually while the target changes immediately.
4. Disable automatic control (register5 = 0), set the pump (register3) to100,
   and observe the level/alarm. Do not equate this simulation with a physical
   safety system. Restore automatic mode (register5 = 1).
5. In an isolated lab, temporarily block AppSrv → OT TCP502 in OPNsense and
   retest. Compare failed access with the simulator's continuing local process.
   Remove your temporary rule before leaving the exercise.

```bash
python3 /opt/ot-lab/OT-PROCESS/client.py --host 192.168.3.20
python3 /opt/ot-lab/OT-PROCESS/client.py --host 192.168.3.20 --write 2 700
python3 /opt/ot-lab/OT-PROCESS/client.py --host 192.168.3.20 --write 5 0
python3 /opt/ot-lab/OT-PROCESS/client.py --host 192.168.3.20 --write 3 100
python3 /opt/ot-lab/OT-PROCESS/client.py --host 192.168.3.20 --write 5 1
```

## Evidence and questions

Save a short capture with a read and a write, before/after register values,
your firewall result and a diagram of LAN2 → OPNsense → LAN3. Does Modbus here
authenticate the operator or encrypt register values? Which controls could
limit who can change the target? Document your restored configuration.

## Finish

On OT-SRV01: `cd /opt/ot-lab/OT-WATER-TANK && sudo docker compose down`.
Process state is memory-only and resets next start. Save captures before closing
Wireshark. See also [visual HMI](../OT-HMI/README.md).

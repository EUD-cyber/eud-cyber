# OT-001.02 · Observe and control a water tank with Modbus TCP

**Exercise code:** OT-001.02 · **Difficulty:** 02 — Easy / medium.

## Lab requirements

- OT-SRV01 on LAN3; AppSrv01 on LAN2; Kali/GuacVM browser client. OPNsense; OVS or SONiC with the required lab LANs.
- Prepare the OPNsense LAN3 gateway and Docker/Compose. Start this exercise’s OT projects manually; see its setup below.
- Tank simulator and Modbus client.

## CyberLab preparation

### Required components and network

Select OT-SRV01 on LAN3/OT (default192.168.3.20), AppSrv01 on LAN2 (192.168.2.25), OPNsense and a browser client. Single OT-SRV01 does not add LAN3 to an existing firewall: prepare OPNsense LAN3/gateway first and verify routing. SONiC uses VLAN300; OVS needs the separate LAN3 bridge. Use data IPs, not OOBM. Fresh hosts prepare `/opt/ot-lab/` files but do not start OT containers. If files are absent, follow the role-specific `ot_assets.py --role ot` / `--role app` download steps in the OT-LAB guide; do not run both host roles blindly. Verify Docker/Compose and `python3 /opt/ot-lab/OT-PROCESS/client.py --help`. Start the tank on OT-SRV01 with `cd /opt/ot-lab/OT-WATER-TANK` and `sudo docker compose up -d --build` (cooling uses OT-COOLING/TCP1502). Before continuing, run a real Modbus read from AppSrv01 and observe changing values. Stop your test stacks with `docker compose down` in their own folders afterwards; do not delete shared volumes.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Purpose

Read a simulated process, change its target and explain the relationship between
network commands and process behavior. This is a safe software simulation, not
an industrial controller or a complete model of a physical tank.

## Preparation

Use OT-SRV01 on LAN3 (`192.168.3.20`) and AppSrv01 on LAN2 (`192.168.2.25`).
Docker/Compose and the exercise files must be present. Existing VMs can fetch
the files using the [OT download guide](../../../../INSTALLFILES/DOCKERFILES/OT-LAB/README.md#existing-vms--manual-download).
Review [tank setup](../../../../INSTALLFILES/DOCKERFILES/OT-WATER-TANK/README.md)
and the [register map](../../../../INSTALLFILES/DOCKERFILES/OT-PROCESS/README.md).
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
Wireshark. See also [visual HMI](../OT-003.03/README.md).

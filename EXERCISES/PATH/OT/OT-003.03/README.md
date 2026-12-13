# OT-003.03 · Build a visual HMI across network zones

**Exercise code:** OT-003.03 · **Difficulty:** 03 — Medium.

## Lab requirements

- OT-SRV01 on LAN3; AppSrv01 on LAN2; Kali/GuacVM browser client. OPNsense; OVS or SONiC with the required lab LANs.
- Prepare the OPNsense LAN3 gateway and Docker/Compose. Start this exercise’s OT projects manually; see its setup below.
- Tank/cooling simulator and FUXA on AppSrv01.

## CyberLab preparation

### Required components and network

Select OT-SRV01 on LAN3/OT (default192.168.3.20), AppSrv01 on LAN2 (192.168.2.25), OPNsense and a browser client. Single OT-SRV01 does not add LAN3 to an existing firewall: prepare OPNsense LAN3/gateway first and verify routing. SONiC uses VLAN300; OVS needs the separate LAN3 bridge. Use data IPs, not OOBM. Fresh hosts prepare `/opt/ot-lab/` files but do not start OT containers. If files are absent, follow the role-specific `ot_assets.py --role ot` / `--role app` download steps in the OT-LAB guide; do not run both host roles blindly. Verify Docker/Compose and `python3 /opt/ot-lab/OT-PROCESS/client.py --help`. Start the tank on OT-SRV01 with `cd /opt/ot-lab/OT-WATER-TANK` and `sudo docker compose up -d --build` (cooling uses OT-COOLING/TCP1502). On AppSrv01 start `/opt/ot-lab/OT-FUXA` manually with `sudo docker compose up -d --build` and check `ps`/logs. Open FUXA1881 and configure Modbus device/register tags yourself; the initial FUXA dashboard is empty. Before continuing, run a real Modbus read from AppSrv01 and observe changing values. Stop your test stacks with `docker compose down` in their own folders afterwards; do not delete shared volumes.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

## Purpose and preparation

Use FUXA on AppSrv01 to display and control a simulator on OT-SRV01. Complete
the [tank exercise](../OT-001.02/README.md) first so the process is running.
See [FUXA setup](../../../../INSTALLFILES/DOCKERFILES/OT-FUXA/README.md) and its
upstream documentation for editor-specific controls. No HMI dashboard is
automatically imported.

On AppSrv01:

```bash
cd /opt/ot-lab/OT-FUXA
sudo docker compose up -d
```

Open `http://192.168.2.25:1881` from a reachable lab browser. This address is on
LAN2; a browser outside the lab needs an appropriate lab connection/forward.

## Tasks

1. Add a Modbus TCP device for `192.168.3.20:502`, unit1, one-second polling.
2. Add holding-register tags for level address1, target2, pump3 and alarm7.
   Divide level/target by10 for percentages. Confirm FUXA's zero/one-based
   address convention against the [register map](../../../../INSTALLFILES/DOCKERFILES/OT-PROCESS/README.md).
3. Create a page with a level indicator, target value, pump value and alarm lamp.
   Start with read-only controls. Compare the display with the Python client.
4. Add a writable target control; change60% to70%. Confirm the write packet
   and the process response. Do not issue direct pump writes in automatic mode
   and expect them to remain: the simulator updates that output each second.
5. Stop the tank temporarily. How does the HMI communicate unavailable data?
   Distinguish stale values from current process measurements.

## Evidence, persistence and finish

Save your FUXA project, a screenshot and a short Modbus capture. Explain why
HMI traffic crosses OPNsense but HMI/browser traffic may follow a different path.
Document who can reach the unauthenticated lab HMI and a suitable segmentation
policy. Stop FUXA with `sudo docker compose down`; its named volumes retain
the project. `down --volumes` deletes it permanently. Stop the tank separately.

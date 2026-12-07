# Build a visual HMI across network zones

## Purpose and preparation

Use FUXA on AppSrv01 to display and control a simulator on OT-SRV01. Complete
the [tank exercise](../OT-WATER-TANK/README.md) first so the process is running.
See [FUXA setup](../../INSTALLFILES/DOCKERFILES/OT-FUXA/README.md) and its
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
   address convention against the [register map](../../INSTALLFILES/DOCKERFILES/OT-PROCESS/README.md).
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

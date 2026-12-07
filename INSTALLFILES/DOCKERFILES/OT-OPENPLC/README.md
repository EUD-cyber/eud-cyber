# OpenPLC v4 — optional programmable runtime

Run on OT-SRV01 when you want to develop your own PLC logic. This is separate
from the ready-to-run tank/cooling simulators; no PLC project, Modbus plugin
configuration or credentials are provisioned by CyberLab.

```bash
cd /opt/ot-lab/OT-OPENPLC
sudo docker compose up -d
sudo docker compose logs --tail 50
curl -k https://192.168.3.20:8443/api/version
```

Port 8443 is the HTTPS runtime API used by the compatible **desktop OpenPLC
Editor**, not the old browser-based editor. Follow the
[official runtime Docker guide](https://github.com/Autonomy-Logic/openplc-runtime/blob/main/docs/DOCKER.md)
and [OpenPLC project](https://github.com/Autonomy-Logic/openplc-runtime) for
Editor connection, authentication, deployment and I/O/plugin configuration.
`curl -k` is a local lab certificate test only. A published TCP 5020 mapping
does not create a Modbus server: the deployed project/plugin must enable it on
container port 502. Do not expect the simulator's register map here.

Overrides: `OT_BIND_IP`, `OPENPLC_API_PORT`, `OPENPLC_MODBUS_PORT`. Only two
runtime scheduling capabilities are added; no privileged mode or host devices
are exposed. Limit 1 GiB / 1 CPU. Official image pinned by digest. Runtime data
is retained in a named volume. Stop with `sudo docker compose down`; restart
policy is disabled. `sudo docker compose down --volumes` permanently resets
this project's runtime data. Upstream license: GPLv3; preserve upstream notices.

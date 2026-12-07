# FUXA — browser HMI on AppSrv01

FUXA provides a visual HMI for reading/writing the OT simulator across LAN2 and
LAN3. It runs on AppSrv01; the process remains on OT-SRV01. This first version
supplies the application, not an imported HMI dashboard.

```bash
cd /opt/ot-lab/OT-FUXA
sudo docker compose up -d
sudo docker compose logs --tail 30
```

Open `http://192.168.2.25:1881` from a lab browser (or create a lab forwarding
connection). In FUXA add a Modbus TCP device, host `192.168.3.20`, port502,
unit1; use holding registers and a one-second poll. Map process value address1
and target address2, scaled by10. Some clients display zero-based address1 as
40002: confirm the address convention when entering tags. Start with read-only
indicators, then add a target control. See the
[full register map](../OT-PROCESS/README.md) and
[upstream documentation](https://github.com/frangoteam/FUXA/wiki).

The tank must be started first. Capture on the AppSrv/OT switch port and inspect
Modbus reads and target changes. For cooling use TCP1502 instead. Bind address
and port overrides: `IT_BIND_IP`, `FUXA_PORT`. No host/OOBM-wide listener is used
by default. Memory1 GiB / CPU1; start fewer stacks on Mini.

Stop with `sudo docker compose down`. Named volumes retain HMI configuration,
database, logs and images. `down --volumes` permanently deletes them. No automatic
restart. Image pinned by digest; [FUXA](https://github.com/frangoteam/FUXA) is MIT licensed.

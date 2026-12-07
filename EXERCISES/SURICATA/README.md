# Suricata IDS

- **Suricata:** AppSrv01 includes `/opt/suricata/docker-compose.yml`, configuration
  and rule files. Inspect the configured interface (`ens18` in the supplied
  recipe) against the actual guest before starting. Confirm the sensor really
  sees the selected traffic; sharing a LAN alone does not provide all unicast
  traffic. Start/stop from `/opt/suricata` with `docker compose up -d` / `down`.
  If absent, get [the Compose file](../../INSTALLFILES/DOCKERFILES/SURICATA/docker-compose.yml)
  and all three [configuration files](../../INSTALLFILES/DOCKERFILES/SURICATA/suricata).

To retrieve the optional nested configurations, clone the repository inside the
chosen guest, then copy only the desired folder. For example, on AppSrv01:

```bash
git clone --depth 1 https://github.com/EUD-cyber/eud-cyber.git ~/cyberlab-exercises-repo
sudo mkdir -p /opt/suricata
sudo cp -a ~/cyberlab-exercises-repo/INSTALLFILES/DOCKERFILES/SURICATA/. /opt/suricata/
```

Inspect before starting; do not overwrite a working customized stack. Install
`git` first if absent. For repeatability, check out a reviewed commit instead of
using the changing branch tip.

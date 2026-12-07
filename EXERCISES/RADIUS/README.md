# RADIUS and LDAP

- **RADIUS / LDAP:** AppSrv01 prepares `/opt/radius` from the
  [RADIUS files](../../INSTALLFILES/DOCKERFILES/RADIUS). Check client IPs, shared
  secrets, LDAP configuration and logs before starting. The folder's Compose
  file and relative `freeradius/` and `ldap/` files must be kept together. Compare
  valid/invalid authentication. This does not automatically add switch NAC.

To retrieve the optional nested configurations, clone the repository inside the
chosen guest, then copy only the desired folder. For example, on AppSrv01:

```bash
git clone --depth 1 https://github.com/EUD-cyber/eud-cyber.git ~/cyberlab-exercises-repo
sudo mkdir -p /opt/radius
sudo cp -a ~/cyberlab-exercises-repo/INSTALLFILES/DOCKERFILES/RADIUS/. /opt/radius/
```

Inspect before starting; do not overwrite a working customized stack. Install
`git` first if absent. For repeatability, check out a reviewed commit instead of
using the changing branch tip.

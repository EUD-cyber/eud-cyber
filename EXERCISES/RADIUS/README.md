# RADIUS and LDAP

## Authentication and failure diagnosis

1. Inspect AppSrv01's Compose/configuration files before starting the project.
   Record LDAP test identity, RADIUS client source IP and shared secret. Keep
   the LDAP bind/admin credential separate from the user's password.
2. Configure an OPNsense RADIUS test server for AppSrv01's LAN address. Match
   the actual request source IP in clients.conf. Keep the existing administrator
   session and local authentication; do not replace the only working login path.
3. Use the diagnostic authentication test with a valid user, an invalid password
   and an unknown user. Record Access-Accept/Reject and relevant server logs.
4. In a saved exercise configuration introduce a wrong shared secret, then a
   wrong client-source entry. Compare timeouts/rejections and explain why these
   are different from a directory password failure. Restore each change.
5. Inspect UDP1812 traffic where available. Which attributes are visible? Do not
   describe traditional RADIUS as encrypting the entire connection.
6. Explain what authorization/accounting evidence you actually have. Successful
   authentication alone does not demonstrate accounting or switch802.1X/NAC.

Deliver a four-case test matrix, sanitized configuration and failure evidence.
Restore secrets/client entries, retain local admin access and stop the stack.
Source inspiration: [IU AAA](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-3/dag-1-session-4/aaa.md).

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

## Further exercises

- [LDAP user lifecycle](USER-LIFECYCLE/README.md)
- [Authentication versus authorization](AUTHORIZATION/README.md)

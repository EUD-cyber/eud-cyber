# HTTP/HTTPS connections and host NAT

Settings remains **without login**, as requested for this lab. Anyone with portal
access can administer its connections and managed forwarding rules.

Choose HTTP or HTTPS **as spoken by the destination host**, its IP/hostname and
destination port. HTTP suggests 80 and HTTPS 443; you supply/confirm the actual
VM port, for example 8080 or 8443. The external GUACVM port is selected by the
backend automatically and shown after saving. The destination must
resolve to one IPv4 address reachable through GUACVM's lab interface `eth1`.
The helper also rejects loopback, multicast, link-local and GUACVM's own lab IP.

The portal opens `http(s)://<GUACVM hostname>:<external port>`. NAT forwards TCP
unchanged: it does not convert HTTP to HTTPS, terminate TLS or replace a website
certificate. A self-signed destination certificate remains self-signed. External
firewalls between the browser and GUACVM must also allow the chosen port.
Website credentials are entered on that website; they are not put into NAT.
HTTP/HTTPS connections create **no Guacamole database connection**.

## Architecture and recovery

Automatic external port selection scans 3000–65535 and skips reserved management
ports, all listening TCP ports, live DNAT/REDIRECT ports (including our own rules
awaiting removal), and ports already assigned in PostgreSQL. Allocation runs
under the same DB transaction/advisory lock as connection creation; concurrent
portal requests see committed assignments even before the firewall is applied.
The host helper's allocation/preflight also uses its host lock. Apply checks for
conflicts again; a later external listener race is reported as pending rather
than overwriting another service. Edits and exact idempotent retries retain the
assigned port. After an actual deletion/apply, a port can be reused.

For the JSON API, omit `externalPort` (or send null) for automatic allocation on
creation. For edits, omission/null preserves the current port. Existing API
clients can still send an explicit `externalPort`, subject to the same validation.
The destination `port` is required for HTTP/HTTPS; it is never inferred by the
backend. The mutation response includes the assigned `externalPort`.

Update both `scripts/nat_manager.py` and `topology-api/connections.py`, plus the
frontend assets, when upgrading an existing GUACVM: an older helper does not
support the `/allocate` request. Restart guac-nat-api and recreate topology-api.

- PostgreSQL remains the desired source of truth. Web metadata stores destination
  protocol, host, destination port, external port and a stable NAT key.
- Before commit, a local helper validates the complete proposed rule set against
  duplicate ports, listeners, reserved management ports, foreign DNAT/REDIRECT
  rules, DNS and the destination route. Failure rolls back the DB mutation.
- Web writes return HTTP **202** with `natStatus: pending` after DB commit.
  Gunicorn workers reconcile a durable DB revision to the host every two seconds;
  the advisory DB lock prevents old revisions from overwriting newer ones.
  Settings polls and displays `NAT aktiv` or `NAT afventer`, including helper
  errors. Scripts should GET `/api/vm-connections` until `nat.state` is `active`.
- Host apply failure leaves the committed desired state pending and retries. It
  does not claim a distributed DB/firewall transaction. A lost response/crash
  after firewall apply is safe: the same desired state is applied again.
- `guac-nat-api.service` exposes a root-only Unix socket, mounted into topology-api.
  It accepts only validated rule objects at `/validate` and `/apply`, not shell
  commands, arbitrary paths or iptables text. The API container gets neither
  privileged mode, network-admin capabilities nor the Docker socket.
- `nat.sh apply|status|remove` delegates to this same host helper. Desired host
  configuration persists at `/var/lib/cyberlab-nat/rules.json` (mode 0600), not in
  edited shell source. `apply` restores it after reboot; `remove` clears live
  rules while retaining desired configuration for a later `apply`.
- iptables-restore replaces only the three Cyberlab chains. Other chains,
  including Docker, remain untouched. A failure across nat/filter table commits
  restores only the previous Cyberlab chain contents. Host configuration is
  written atomically after successful apply. Netfilter rules for already-open
  connections may remain in conntrack until those connections close.
- Hiding a portal entry does not close its forwarded port; **Fjern** removes the
  mapping. Editing destination/port replaces the mapping under the same NAT key.
  Existing Wazuh :3001 → 172.20.0.20:443 and OPNsense :3002 → 172.20.0.2:443
  are supported and editable/removable. The direct `/guacamole` link remains a
  direct portal URL and does not claim port 443 as a NAT mapping.

NAT and portal metadata are lab-scoped. The normal model is one GUACVM/host
helper per lab; do not point different lab instances at the same helper socket.

## Fresh install and existing GUACVM update

Fresh cloud-init downloads `scripts/nat_manager.py`, `topology-api/nat_client.py`,
updated frontend/API files and the new `nat.sh`. It installs Python 3/iproute2,
creates the host state/socket directories and enables `guac-nat-api.service`.
Use the current cloud-init snippet, not a cached pre-feature snippet.

An already running GUACVM needs a **host update**, not just browser refresh:

If the old `NAT_RULES` array was manually extended, retain that source and its
iptables snapshot and migrate those entries before enabling management. Initial
takeover rejects unrecognized DNAT entries in Cyberlab's existing chain instead
of silently dropping them. The two stock mappings are recognized automatically.

1. Back up the database with the backup helper and retain a protected copy of
   `/opt/guacamole`, `/var/lib/cyberlab-nat` if present and `iptables-save` output.
2. Stop topology-api before replacing its code. Copy the changed API/frontend,
   `nat.sh`, and `scripts/nat_manager.py` from the reviewed release. Preserve DB
   volumes, `/opt/guacamole/data`, and current passwords.
3. Add `GUACVM_NAT_SOCKET: /run/cyberlab-nat/manager.sock` and the read-only bind
   mount `/run/cyberlab-nat:/run/cyberlab-nat:ro` to topology-api in Compose.
4. Install the `guac-nat-api.service` unit shown in `GUACVM_userdata.yaml`.
   Create `/run/cyberlab-nat` (0750), `/var/lib/cyberlab-nat` (0700), and
   `/run/xtables.lock` through the persistent tmpfiles rule below. Ensure Python
   3, iproute2 and iptables are installed.
5. Run `systemctl daemon-reload`, `systemctl restart guac-nat`, then
   `systemctl enable --now guac-nat-api`. Recreate topology-api with Compose;
   refresh the browser. The initial DB revision reconciles automatically.

If the helper is missing, SSH/RDP/VNC continue working; web writes fail with an
actionable helper error. Inspect `systemctl status guac-nat-api`, its journal,
`nat.sh status` and the NAT status returned by the API.

### Repair: 226/NAMESPACE after reboot

If the journal says `Failed to set up mount namespacing: /run/xtables.lock:
No such file or directory`, systemd cannot prepare `ReadWritePaths` and Python
never starts. The global lock path was originally touched only during cloud-init;
`/run` is cleared on reboot and iptables-nft does not always recreate this file.
Keep the service's filesystem protection and install the persistent boot rule:

```bash
printf '%s\n' 'f /run/xtables.lock 0600 root root -' | sudo tee /etc/tmpfiles.d/cyberlab-nat.conf >/dev/null
sudo systemd-tmpfiles --create /etc/tmpfiles.d/cyberlab-nat.conf
sudo systemctl restart guac-nat-api.service
sudo systemctl status guac-nat-api.service --no-pager -l
```

The `f` rule does not truncate or replace an existing lock inode. It recreates
the path at every boot. New cloud-init also explicitly orders the API service
after `systemd-tmpfiles-setup.service` and runs the rule during installation.

For rollback, stop topology-api and guac-nat-api, restore the protected DB/code/
Compose/host config copies and reapply that matching desired configuration.
Restoring a DB backup while workers run can race with reconciliation; the DB
restore helper stops topology-api. Restoring the DB only is also reconciled to
the host once workers resume. Keep the pre-update iptables snapshot for manual
recovery; do not blindly restore a whole old firewall over active Docker state.

## Validation

CI tests PostgreSQL metadata/outbox behavior, version/idempotency handling,
failed preflight rollback, pending-helper retry and existing mappings. Host
tests cover ranges/multiport/negative matches, listeners, routing, validation,
and rollback limited to owned chains. An acceptance test uses three disposable
Linux network namespaces and real HTTP and TLS servers to verify actual DNAT,
SNAT, edit, deletion, restart/reapply, conflict rejection and foreign-rule
preservation. Browser tests cover the new fields, generated URLs, generic
placeholders, existing Guacamole workflows and mobile layout.

Actual Proxmox/cloud-init boot and end-to-end traffic through a user's external
network still require lab acceptance. Automatic installer VM discovery/filtering
and install.sh/deploy.sh reconciliation remain separate work.

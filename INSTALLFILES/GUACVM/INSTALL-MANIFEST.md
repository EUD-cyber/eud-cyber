# Selected VM connections on a fresh installation

New GUACVM installations start with **no VM connections and no VM NAT mappings**.
The official Guacamole PostgreSQL schema and administrator account are still
created. Cloud-init no longer downloads/imports `backups/guacamole-db.sql.gz`,
nor seeds the historical `sessions.js` list. `sessions.js` contains an empty
array; the live portal still reads `/api/sessions`.

Archived pre-change files: `nat.sh_bck`, `nginx/web/sessions.js_bck`, and
`scripts/nat_manager.py_bck`. The host NAT engine remains functional; it starts
with an empty rule list rather than the two previously fixed mappings. Existing
database backup/restore tools remain available for explicit operator recovery.

## One declaration per VM

Every VM registered in `installer_menu.py` has a `connections.json` beside its
installer. Example:

```json
{
  "version": 1,
  "component": "NEWVM",
  "name": "New VM",
  "host": "172.20.0.60",
  "category": "Linux",
  "connections": [
    {"key": "ssh", "protocol": "ssh", "port": 22, "username": "ubuntu", "password": "Password1!"},
    {"key": "gui", "protocol": "https", "port": 8443}
  ]
}
```

`protocol` is SSH/RDP/VNC/HTTP/HTTPS (lowercase in JSON); `port` is always the
**destination service port**. Do not put an external port or Guacamole ID in the
profile. Those are allocated and saved by GUACVM. A profile may have several
connections: Kali declares its five VNC displays and SSH; Client01 declares its
five RDP users and SSH. T-Pot uses SSH 64295 and HTTPS 64297, matching its upstream
[management ports](https://github.com/telekom-security/tpotce#remote-access-and-tools).
RDP may declare `parameters` with `ignore-cert` and `security`; other Guacamole
settings remain preserved during ordinary UI editing.

These versioned profiles contain the project's existing shared lab credentials.
Do not commit private passwords. Use Settings for private/manual overrides;
manual changes take ownership and are preserved. Rendered manifests and cached
cloud-init snippets are root-readable only (0600), and reconciliation logs never
print credential-bearing request bodies.

To add a VM type, register its existing installer in `installer_menu.VMS` and
add that VM directory's `connections.json`. The GUACVM renderer and runtime
validator are generic; no central VM/IP/connection-ID table needs editing.
The new VM must still be selectable by the host deployment script, as with
other installer components. The profile host should be reachable over OOBM.

Single-only VM types use `installer_menu.SINGLE_VMS` and are not added to the
Big/Mini component picker. The primary SONiC switch declares its SSH profile at
`SONIC/connections.json` (172.20.0.201:22). A fresh GUACVM discovers an existing
same-lab primary switch and includes it in its manifest. Big/SONiC selects this
one profile automatically. Adding an extra switch later does not update a running
GUACVM manifest/database automatically. Use Settings for that initial test.

Connection profiles control frontend access only. SONiC cabling and access VLANs
are defined by `SONIC/port-plan.json`, not `connections.json`. New ZTD VM roles
also need a reserved port/NIC/bridge variable there and the shared SONiC network
hook in their installer. Known later Single VM installs detect the saved primary
20-port topology and connect to their reserved cables.

## Selection delivery and startup

Both Big and Mini send `GUACVM_COMPONENTS` to the isolated tmux worker, containing
OPNSENSE, GUACVM, KALI01 and VULNSRV01 plus exactly the selected options. Stale
tmux environment values are cleared. `prepare_install.py` loads only those VM
profiles, validates them, and embeds a base64 JSON manifest in fresh cloud-init.

The manifest lives at `/opt/guacamole/data/installation-manifest.json`, mounted
as `/data/installation-manifest.json` in topology-api. Each worker retries the
manifest every five seconds; a cross-worker file lock serializes provisioning.
Stable `install-<component>-<connection>` keys and HMAC fingerprints prevent
duplicates and unnecessary updates across restarts or lost responses. Connection
ownership/fingerprints commit in the same transaction as the Guacamole row,
parameters, permissions and portal registration. HTTP/HTTPS uses the same
preflight/automatic-port/NAT reconciliation as Settings, including pending retry.

The manifest represents the **selected installation plan**, not a VM health
probe: GUACVM can boot before the remaining VM installers finish. A connection
entry does not claim that the target is already running/reachable. Failed
target-VM installation is still reported by its installer; it is not hidden by
portal connection creation. A failed NAT helper retries without duplicating
the already-created Guacamole entries.

Single GUACVM installation without an explicit `GUACVM_COMPONENTS` uses actual
same-lab Proxmox inventory plus GUACVM itself. It does not assume all options
exist. Cross-lab VMs are excluded. A duplicate GUACVM aborts before snippet or
VM changes. Cached snippets are backed up once as `<filename>_bck`, then freshly
rendered for the chosen lab, rather than reusing old static configuration.

## Ownership and updates

This feature does not clear an existing running database. Fresh cloud-init sets
`GUACVM_SEED_MODE=empty`; existing configurations without it retain the legacy
one-time migration. Existing seeded/manual rows are never deleted by startup.
Do not rerun fresh cloud-init or import the historical database over user data.

An API/UI edit or removal of an installer-owned entry changes its source to
`manual`. Future manifest retries neither overwrite it nor resurrect it. Removing
a component from the manifest deletes only entries still owned by the installer.
Reselecting it recreates those installer-owned entries with newly retrieved IDs.
Manual key collisions are left untouched. Editing/adding the corresponding VM
profile on Proxmox alone does not change a running guest: deliver the updated
manifest to that guest's data file; the worker then reconciles it automatically.
Other Single VM additions still use their normal installer; regenerate/deliver
the manifest or use Settings to register their connections in an existing GUACVM.

Rollback: use the pre-change remote backup plus a protected current DB backup.
Restore matching runtime code/configuration; never restore an old whole database
over later manual changes without explicitly accepting that loss. The `_bck`
source files are references; `nat.sh_bck` alone is not a complete runtime rollback.

## Validation

CI generates the official Guacamole 1.6.0 PostgreSQL schema and tests that fresh
connections, sessions and desired NAT start empty while the admin/schema remain.
It tests mandatory/optional profiles, labs 1/16, generic new VM metadata,
idempotency, manual ownership, deselection/reselection, retrieved IDs, RDP
parameters and helper-outage recovery. Existing legacy DB, NAT/systemd,
browser and host installer regressions are retained. Actual Proxmox/cloud-init
boot and target RDP/SSH/VNC handshakes still require lab acceptance.

## Application asset delivery

Per-lab connection manifests remain embedded and root-only. Public application
files are downloaded from the installer checkout commit with verified checksums,
keeping userdata small. See [asset delivery and size-failure recovery](ASSET-DELIVERY.md).

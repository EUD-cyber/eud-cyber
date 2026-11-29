# MrNobody HTTPS origin fix and frontend help

The HTTPS UI proxy preserves the browser's complete Host authority, including
an external NAT port, with `proxy_set_header Host $http_host;`. It retains the
fixed `X-Forwarded-Proto https` header. Only HTTPS `location /` changes; HTTP
blocks, exact Agent transport routes, health routes, GUACVM and NAT rules are
unchanged. Origin and CSRF checks remain enabled without host/port exceptions.

## Installation and updates

The ZTD cloud-init installer downloads
`TESTFILES/ATTACKER-V2/nginx/nordic-incident.conf` and renders it through
`web/lab_mode.py`. `scripts/update.sh` uses the same template and renderer,
backs up the active site, validates with `nginx -t`, reloads nginx, and restores
the prior site on validation/reload failure. It also repairs an outdated active
site when the installed template already matches the download manifest.
No second embedded HTTPS template or new migration is needed.

The new English Master and Slave/Standalone guides use `/help` on their own
frontend. There was no existing Help navigation in the reviewed source, so the
sidebar gains one Help link. The Master job and Detection Validation pages link
to the same route. The route selects separate templates from the loaded role
and uses the existing access boundary. It does not start jobs or accept writes.
All three template dependencies are in fresh-install downloads and the SHA-256
update manifest.

The guides follow the installed GUI and P01–P11 catalogue. Master remote
control is limited to the fixed synthetic P11 job on one registered Agent.
Generic remote phases, scenarios and multi-Agent campaigns remain unsupported.
Online heartbeat, Receiver receipts and imported sensor evidence are described
as separate observations.

## Automated verification

- `tests/mrnobody/https_origin.py` runs real TLS nginx in front of the real Flask
  boundary and P06 route. The old `$host` reproduces `Origin rejected.` with an
  external port. The new template accepts matching external IP/DNS origins on
  different ports and rejects a wrong origin host, port, scheme or missing CSRF.
  Target execution is a test double; the accepted command must include
  `--dry-run` and the P06 Live Lab selection. No target traffic is generated.
- `tests/mrnobody/update_nginx.py` checks download activation, cached-template
  repair, backup of the old HTTPS template, and validation/reload rollback.
- `tests/mrnobody/help.py` checks role separation, English language, one menu
  link, current phase names, install downloads and the invalid-config boundary.
- `tests/mrnobody/help.cjs` navigates the real rendered Master, Slave and
  Standalone pages, checks anchors and no mutation requests, and checks desktop,
  tablet and mobile layouts. P06/P11 and campaign browser regressions are also
  run. Screenshots are produced for visual review.
- The existing Linux install, role, Agent, Lab Mode, administrator, registry/job,
  removal, Detection Validation, P06/P11, Full Incident and UI/backend suites
  cover the surrounding behavior. GitHub Actions includes the new tests.

## Live evidence and remaining acceptance

The user reported that live P06 DRY RUN succeeded after manually changing only
HTTPS `location /` from `$host` to `$http_host`, retaining forwarded HTTPS, at
`https://10.134.71.145:3003` forwarded to Slave HTTPS 443. This is user-reported
live evidence, distinct from automated fixtures. It does not establish that the
permanent code has been installed or that actual P06/P11 traffic was delivered.

After merge, update Master first and Slave second with `sudo mrnobody update`.
An old updater may require a second run. On the lab VMs:

1. Capture `sudo nginx -T` and verify the active HTTPS root Host directive and
   forwarded HTTPS; verify unrelated HTTP/Guacamole/NAT access still works.
2. Open Help on Master and Slave and verify the correct English guide.
3. Repeat P06 Live Lab DRY RUN through the assigned external HTTPS/NAT URL.
   Confirm a wrong Origin is still rejected and valid Origin/CSRF succeeds.
4. Run actual P06 synthetic file delivery and verify size/hash/ACK in Master
   Receiver. Run bounded P11 beacons, stop, and separately clean up target
   artifacts. Match Agent and Campaign IDs and check report synchronization.
5. Exercise Full Incident opt-ins and a fresh ZTD install in the actual lab.
   Validate sensor evidence separately through Detection Validation.

Until deployment and these live checks are recorded, the roadmap task remains
**Afventer labtest**, not **Afsluttet**, even after the code is merged.

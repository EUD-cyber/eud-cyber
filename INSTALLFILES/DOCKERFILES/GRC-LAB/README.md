# Prepare CISO Assistant Community for the risk-register exercise

Use a dedicated instructor-approved Ubuntu guest with enough capacity for the
upstream containers, a current Docker Engine (upstream currently requires 27+),
Compose, Git and SSH. This guest is not supplied by the standard CyberLab
installer. Do not deploy the upstream globally named containers on a shared
AppSrv01. The task is blocked until an administrator prepares this environment.

On that guest, check Docker and retrieve the official project:

```bash
sudo docker version
sudo docker compose version
git clone --single-branch -b main https://github.com/intuitem/ciso-assistant-community.git ~/cyberlab-grc
cd ~/cyberlab-grc
git rev-parse HEAD
less docker-compose.sh
less docker-compose.yml
sudo docker compose config --quiet
```

Record and review the fetched revision and image references; use an approved
release/revision for a repeatable class. After reviewing the startup script,
run `sudo bash ./docker-compose.sh`. Follow its interactive administrator setup;
use lab-only credentials. Check `sudo docker compose ps` and record image IDs.
The upstream quick start uses `https://localhost:8443`. Its test certificate
must be checked as a lab certificate, not added to a machine-wide trust store.

From Kali, open a tunnel to that guest's data-network address:

```bash
ssh -N -L 8443:127.0.0.1:8443 learner@GRC-LAN-IP
```

Replace the account/address, keep the terminal open, then use
`https://localhost:8443` in Kali's browser. Keep GRC network access restricted to
the lab; do not expose this development configuration to the internet. Resolve
occupied local port 8443, SSH access and the actual certificate before proceeding.

The administrator creates the class domain/workspace and grants the student's
account access to create/edit risk assessments, controls and evidence there.
Log in with that student account, create a disposable test record and reopen
it. This is the readiness test; a healthy container alone is insufficient.
UI labels vary by release: use the risk-assessment, risk-scenario and applied-
control objects in the installed version, and record its actual labels.

Export the student's evidence before removing their test objects. For a dedicated
instance, `sudo docker compose down` stops containers but retains the upstream
database files/volumes. Do not delete shared domains or database directories.
Close the tunnel with Ctrl+C. The student guide supplies the risk case.

Sources: [official quick start](https://github.com/intuitem/ciso-assistant-community#quick-start-)
and [local deployment](https://github.com/intuitem/ciso-assistant-doc/blob/main/deployment/local.md).
Review upstream changes before deployment; this repository does not ship a copy
of CISO Assistant or claim an end-to-end tested GRC installation.

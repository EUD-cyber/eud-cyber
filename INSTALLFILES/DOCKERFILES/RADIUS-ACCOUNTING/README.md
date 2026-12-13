# Isolated RADIUS accounting lab

Use a Linux guest with Docker Engine and the Compose plugin, Git and OpenSSL.
This project is independent of the existing LDAP/RADIUS installation and
publishes no host ports. It runs a real FreeRADIUS accounting listener with a
simulated NAS client. It does not create an authenticated network connection.
The NAS-IP-Address and session duration/counters in the inputs are synthetic.

## Retrieve and start

Run inside the assigned AppSrv01/VulnSrv Linux guest, not on Proxmox:

```bash
git clone --depth 1 https://github.com/EUD-cyber/eud-cyber.git ~/cyberlab-accounting-source
cp -a ~/cyberlab-accounting-source/INSTALLFILES/DOCKERFILES/RADIUS-ACCOUNTING ~/cyberlab-accounting
cd ~/cyberlab-accounting
sudo docker version
sudo docker compose version
umask 077
printf 'RADIUS_LAB_SECRET=%s\n' "$(openssl rand -hex 24)" > .env
sudo docker compose config --quiet
sudo docker compose up --build -d --wait radius
sudo docker compose ps
```

Use a new private folder; do not overwrite a working lab. Record the repository
revision, image ID and `freeradius -v` output for reproducibility. The build
needs internet package access; packet exchange after startup stays on the
isolated internal network. A port-binding health check proves a listener,
while an Accounting-Response and a detail record prove request processing.

## Send and inspect

```bash
sudo docker compose run --rm -T nas < start.txt
sudo docker compose run --rm -T nas < interim.txt
sudo docker compose run --rm -T nas < stop.txt
sudo docker compose exec -T radius sh -c 'cat /var/log/freeradius/radacct/*/detail-*'
```

Expect three Accounting-Responses and matching Start/Interim-Update/Stop detail
records for the same Acct-Session-Id. Repeat Start with a wrong secret:

```bash
sudo docker compose run --rm -T -e RADIUS_LAB_SECRET=wrong-lab-secret nas < start.txt
```

Expect a timeout/nonzero exit and no accepted new record for that request.
Check receive timestamps and record counts, not merely the repeated session ID.
No LDAP, Access-Accept or switch 802.1X is demonstrated by this project.

Optional packet observation on the Linux Docker host:

```bash
sudo tcpdump -ni any -c 12 'udp port 1813'
```

Start the capture before sending the three requests. `any` may show a packet
on more than one interface; do not mistake duplicate capture views for retries.
Stop it with Ctrl+C if the limit is not reached. Capture files remain private.

## Stop

Save only sanitised evidence, then run `sudo docker compose down`. The named
volume retains this project's logs. For a fresh repeat, use a new Compose
project name consistently, e.g. `sudo docker compose -p accounting-second ...`.
Delete only your own lab secret file when the lab is retired. Never apply this
project's broad client range to a production or host-exposed RADIUS server.

See the [student exercise](../../../EXERCISES/PATH/IAM/IAM-004.03/README.md).

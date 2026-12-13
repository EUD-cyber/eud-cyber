# APPSEC-001.01 · Juice Shop — use the upstream exercises

**Exercise code:** APPSEC-001.01 · **Difficulty:** 01 — Easy.

## Lab requirements

- Kali01/02; VulnSrv01/02 (Juice Shop). OPNsense; OVS or SONiC with the required lab LANs.
- Prepare Docker/Compose and start Juice Shop. Proxy tasks also require Burp Suite or ZAP; white-box review needs matching source code.

## CyberLab preparation

### Required components and network

OPNsense, GuacVM, Kali01/02 and one selected VulnSrv. Use the VulnSrv data-network address, not its OOBM IP; defaults are VulnSrv01 192.168.1.20 or VulnSrv02 192.168.2.21. Permit only the intended test flow through OPNsense when crossing LANs.

### Setup before starting

On the VulnSrv check `sudo docker version` and `sudo docker compose version`. Start the prepared Juice Shop project from `/opt/juiceshop` with `sudo docker compose up -d` only if it is not already running. If files are missing, use the complete download block in the Juice Shop guide below. On Kali check `curl`, browser DevTools and your reviewed proxy tool; configure the proxy browser before using it. Optional tools are not implied by VM deployment.

### Ready check and reset

From Kali, open `http://<VulnSrv-LAN-IP>:3010` and save a normal response; confirm the project with `sudo docker compose ps` on the server. Create synthetic training accounts. Resolve listening/routing/DNS failures before any challenge. Stop only your own project when done; do not remove shared volumes.

Start the prepared stack on VulnSrv01 or VulnSrv02:

```bash
cd /opt/juiceshop
sudo docker compose pull
sudo docker compose up -d
sudo docker compose ps
```

Open `http://<VulnSrv-LAN-IP>:3010` from Kali. This is the port published by
CyberLab's nginx proxy. A browser on another network needs an explicit portal
HTTP connection/forwarding rule. Follow the challenges and Score Board in the
application, using Juice Shop's own teaching material:

- [Official OWASP Juice Shop project](https://owasp.org/www-project-juice-shop/)
- [Official companion guide — Pwning OWASP Juice Shop](https://pwning.owasp-juice.shop/)

Choose beginner challenges first, then compare requests, responses and proxy
logs. Use the companion guide's hints/solutions for the installed version;
CyberLab does not maintain a duplicate challenge list.

If the files are absent, download this stack first:

```bash
mkdir -p ~/cyberlab-exercises/juiceshop
cd ~/cyberlab-exercises/juiceshop
BASE=https://raw.githubusercontent.com/EUD-cyber/eud-cyber/main/INSTALLFILES/DOCKERFILES/JUICESHOP
curl -fL --retry 3 "$BASE/docker-compose.yml" -o docker-compose.yml
curl -fL --retry 3 "$BASE/default.conf" -o default.conf
sudo docker compose pull
sudo docker compose up -d
```

Stop with `sudo docker compose down` from that same directory. This retains the
named data volume; deleting volumes is a separate destructive reset. Existing
stacks use restart policies, so stop/remove containers when the exercise ends
if they must stay off after reboot.

## Further exercises

[Business logic and role enforcement](../APPSEC-005.04/README.md) covers Deluxe Fraud, Payback Time and Admin Registration with version-aware evidence tasks.

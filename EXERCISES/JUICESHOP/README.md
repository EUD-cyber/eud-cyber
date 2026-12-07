# Juice Shop — use the upstream exercises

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

[Business logic and role enforcement](BUSINESS-LOGIC/README.md) covers Deluxe Fraud, Payback Time and Admin Registration with version-aware evidence tasks.

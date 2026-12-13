# NETSEC-009.03 · Apache TLS and mTLS: client identity before and after import

**Exercise code:** NETSEC-009.03 · **Difficulty:** 03 — Medium.

## Lab requirements

- Kali01/02 with Python and Wireshark; AppSrv01 with Docker/Compose and the TLS-MTLS project.
- OPNsense; OVS or SONiC with the required lab LANs. Start Apache and generate the lab certificates. SONiC mirroring, Wazuh and Windows are not required.

## CyberLab preparation

### Required components and network

Use Kali01/02 as the client with Python 3.10+ and desktop Wireshark, and AppSrv01 with a working Docker Engine and Compose v2 as the Apache server. Use AppSrv's data-network IP (default 192.168.2.25), not Proxmox or GuacVM management. Allow only the lab client's source network to TCP8443/8444 in the relevant OPNsense zone policy. SONiC, Wazuh and the portal capture viewer are not required. Administrative SSH/file transfer is separate from the HTTPS data flow.

### Setup before starting

Fetch both INSTALLFILES/DOCKERFILES/TLS-MTLS and INSTALLFILES/TESTFILES/TLS-MTLS from the same reviewed Git revision on AppSrv; fetch TESTFILES/TLS-MTLS on Kali. Build manually, run the cert-init profile once, check httpd -t, then start only apache as described below. Image download/build needs Internet. Copy only runtime/export to the client; never copy the CA signing key or server key. No running service is implied by deploying either VM.

### Ready check and reset

Verify docker compose ps, the actual server IP, the client route and a TLS HTTP200 on port 8444. mTLS on 8443 must fail before importing the client identity and succeed afterwards. Capture the Kali interface carrying that data flow before starting requests. Stop the Compose project, clear Wireshark's keylog preference and stop any mirroring afterwards. Archive only your own client identity/keylog/capture directories to repeat; retain your original capture for comparison.

[Exercise library](../../../README.md)

## Purpose

Compare server-only TLS authentication with mTLS on one Apache server. Both encrypt traffic. A certificate establishes identity; application authorization remains separate.

## 1. Prepare the checkout on AppSrv

Run on AppSrv as your lab account, not on the Proxmox host. Use a fresh directory. The examples use main; for repeatable lessons check out the instructor's published reviewed commit before building. Until these changes are published, raw main downloads will not contain this exercise.

```bash
git clone --filter=blob:none --sparse https://github.com/EUD-cyber/eud-cyber.git ~/cyberlab-tls-mtls
cd ~/cyberlab-tls-mtls
git sparse-checkout set INSTALLFILES/DOCKERFILES/TLS-MTLS INSTALLFILES/TESTFILES/TLS-MTLS
git rev-parse HEAD
cd INSTALLFILES/DOCKERFILES/TLS-MTLS
docker --version
docker compose version
```

If Docker/Compose is missing or the server/data network is unavailable, stop and have the instructor prepare that prerequisite. Do not install Docker on the Proxmox host for this task.

## 2. Generate identities and start Apache

The default data IP is 192.168.2.25. If your server differs, create .env with LAB_BIND_IP set to its actual IPv4 address before certificate generation. The SAN includes mtls.lab.test and that IP. This is a private lab CA, valid for 30 days.

```bash
sudo docker compose config --quiet
sudo docker compose build
sudo docker compose --profile setup run --rm cert-init
sudo chown -R "$(id -u):$(id -g)" runtime/export
sudo docker compose run --rm --no-deps apache httpd -t
sudo docker compose up -d apache
sudo docker compose ps
sudo docker compose logs --tail 30 apache
```

Require Syntax OK before continuing. Record the image ID and actual versions. The stack serves the same static marker on both ports. SSLVerifyClient none on 8444 differs from SSLVerifyClient require on 8443. Both use TLS 1.3. You do not weaken certificate verification on the client.

## 3. Prepare the client files on Kali

Use a separate fresh checkout on Kali. Select the same published revision as AppSrv. Enter an SSH login that actually reaches your AppSrv lab account; the remote relative path assumes the AppSrv checkout is in that account's home directory. File transfer may use a permitted management path, but the HTTPS target remains the data IP.

```bash
git clone --filter=blob:none --sparse https://github.com/EUD-cyber/eud-cyber.git ~/cyberlab-tls-mtls
cd ~/cyberlab-tls-mtls
git sparse-checkout set INSTALLFILES/TESTFILES/TLS-MTLS
cd INSTALLFILES/TESTFILES/TLS-MTLS
python3 --version
read -r -p "AppSrv SSH login (user@address): " APP_SSH
scp -r "$APP_SSH:cyberlab-tls-mtls/INSTALLFILES/DOCKERFILES/TLS-MTLS/runtime/export" certs
chmod 700 certs
chmod 600 certs/client-key.pem certs/client.p12
ip route get 192.168.2.25
```

Check that certs contains ca.pem, client.pem, client-key.pem and client.p12, and that client-identity does not exist yet. The certificates are supplied, but the Python client has not imported its identity. The import is application-local; it does not change Windows/Linux system trust.

## 4. Start packet capture before the requests

On Kali, open Wireshark and select the interface shown after dev in ip route get. Start a capture with the following capture filter (replace the IP if needed). The client is on a different VM from Apache, so this is not a loopback capture.

```text
host 192.168.2.25 and (tcp port 8443 or tcp port 8444)
```

A direct capture on the Kali client works without SONiC/mirroring. For the GuacVM viewer, first provision the optional Wireshark/SONiC capture setup, choose the correct client source port and direction, and prove that mirror0 sees this flow. The portal PCAP upload does not upload TLS keylogs. Prefer desktop Wireshark for the keylog steps.

## 5. Compare TLS and mTLS before import

Run on Kali in TESTFILES/TLS-MTLS. --host is the actual server data IP; mtls.lab.test is the expected certificate name and does not require changing DNS because the helper connects to the IP directly.

```bash
python3 client.py tls --host 192.168.2.25
python3 client.py mtls --host 192.168.2.25
```

First expect HTTP/1.1 200 and CYBERLAB-TLS-MTLS. Then expect a certificate_required alert/error and no HTTP200. Both clients validate the server. An expected rejection exits nonzero; do not treat it as a broken exercise.

## 6. Import the client identity and retry the same mTLS request

The import copies the supplied PEM identity into the helper's private client-identity folder, then subsequent requests load it automatically. The server configuration remains unchanged.

```bash
python3 client.py import
python3 client.py mtls --host 192.168.2.25
python3 client.py mtls --host 192.168.2.25 --no-cert
```

Expect HTTP200 after import, then rejection again with --no-cert. On AppSrv inspect sudo docker compose logs --tail 50 apache: successful mTLS has client_verify=SUCCESS and client_cn=lab-client; TLS has NONE. A failed handshake need not reach Apache's HTTP access log.

## 7. Inspect encrypted and decrypted traffic

Stop capture and save own-tls-mtls.pcapng. Before loading secrets, inspect endpoints, ClientHello/ServerHello and the encrypted records. TLS 1.3 also encrypts the certificate exchange after ServerHello; an outer Application Data record does not necessarily mean HTTP.

The helper writes session.keys beside client.py using Python's TLS keylog support. In Wireshark choose Edit > Preferences > Protocols > TLS > (Pre)-Master-Secret log filename and select its absolute path. Reload the capture. If necessary use Analyze > Decode As for TLS on the ports. Find server Certificate/CertificateVerify in both modes, CertificateRequest only for mTLS, an empty client certificate list before import and a client Certificate/CertificateVerify after import. A GET can be sent before the rejection arrives; only an accepted HTTP response/server log proves handling. Use Follow > TLS Stream and Statistics > Flow Graph, restricted to the displayed stream. A Close Notify is normal closure.

## 8. Optional: import the PKCS#12 identity in a browser

Use a disposable Firefox profile on Kali. On first run, create the profile directory and launch a separate process with its own keylog:

```bash
mkdir -p "$HOME/cyberlab-mtls-browser/profile"
chmod 700 "$HOME/cyberlab-mtls-browser"
SSLKEYLOGFILE="$HOME/cyberlab-mtls-browser/browser.keys" firefox --no-remote --profile "$HOME/cyberlab-mtls-browser/profile"
```

In that profile, import certs/ca.pem under Settings > Privacy & Security > Certificates > View Certificates > Authorities and trust it for identifying websites. Browse https://192.168.2.25:8444 first; do not bypass certificate warnings. Port 8443 fails before client import. Import certs/client.p12 under Your Certificates (password lab-only), then fully close and relaunch the same disposable process so a new TLS connection is made. Select lab-client if prompted and retry 8443. Browser labels vary by version. Verify browser.keys is nonempty and use it for the browser capture, not the Python session.keys. This browser import is separate from python3 client.py import.

## Filters and flow diagrams

Use display filters tcp.port == 8444, tcp.port == 8443, tls.handshake.type == 13, tls.handshake.type == 11 and tls.handshake.type == 15. Isolate a connection with tcp.stream eq N; numbers depend on the capture.

[Student files](../../../../INSTALLFILES/TESTFILES/TLS-MTLS/README.md) include client.py, tls-flow.png and mtls-flow.png. Record your own Apache traffic in steps 4-7 and use the matching locally generated session.keys. Stream numbers and packet numbers depend on your capture. There are no pre-generated private keys or key-bearing captures to download from Git.

TLS authenticates the server:

![TLS flow: server authentication](../../../../INSTALLFILES/TESTFILES/TLS-MTLS/tls-flow.png)

mTLS adds client authentication (orange steps):

![mTLS flow: mutual authentication](../../../../INSTALLFILES/TESTFILES/TLS-MTLS/mtls-flow.png)

## Which key belongs where?

| File | Generated on | Use |
|---|---|---|
| runtime/ca/ca-key.pem | AppSrv, cert-init | Signs lab certificates; stays on the server |
| runtime/server/server-key.pem | AppSrv, cert-init | Apache's server identity; stays on the server |
| runtime/export/client-key.pem | AppSrv, cert-init | Copied into Kali's certs directory for client authentication |
| session.keys | Kali, during client.py connections | Loaded in Wireshark to decrypt those sessions |
| browser.keys | Kali, optional Firefox process | Loaded in Wireshark for the browser's own sessions |

On Kali, obtain and check the exact keylog path:

```bash
realpath session.keys
test -s session.keys && echo "Session keys are present"
```

Select that path as Wireshark's (Pre)-Master-Secret log filename. The session
secrets decrypt TLS 1.3, not the CA/server/client private identity keys.

## Evidence and cleanup

Submit software versions, Git revision, topology, capture interface, UTC timestamps and expected/actual results for TLS, mTLS before import, mTLS after import and the negative control. Include selected packet references and server log rows. Explain CA certificate, client certificate, private key and session secrets. Explain why a server RSA private key alone cannot decrypt TLS 1.3 and why a valid client certificate does not grant administrator permissions.

On AppSrv run sudo docker compose down in the server directory. Clear the Wireshark keylog preference, stop capture/mirroring and close Firefox. Retain your original capture; archive or remove only your own keylogs, temporary browser profile, copied certificates and imported identities. Repeat by renaming client-identity to an unused archive name. New identities require stopping the server, archiving runtime and replacing the client's certs/client-identity. Never commit runtime, live captures or session keys.

## Progression and scope

Required knowledge: TCP, TLS certificate chains, Docker Compose and Wireshark filters. Complete the [Wireshark introduction](../NETSEC-001.01/README.md) first. [TLS session-key analysis](../NETSEC-006.04/README.md) is recommended preparation; continue with [authentication versus authorization](../../IAM/IAM-003.04/README.md).

Partial training: H3/H4 Network Security 1 goal 4 and Data Security 1 goal 1. Evidence is the certificate validation, accepted/rejected flows and encrypted/decrypted comparison. No complete achievement of the broader objectives is claimed.

## Sources and status

[Apache SSLVerifyClient](https://httpd.apache.org/docs/2.4/mod/mod_ssl.html#sslverifyclient), [Wireshark TLS](https://wiki.wireshark.org/TLS), [Python ssl](https://docs.python.org/3/library/ssl.html).

Run Docker/Apache runtime acceptance on the actual lab VMs before calling this stack lab-tested.

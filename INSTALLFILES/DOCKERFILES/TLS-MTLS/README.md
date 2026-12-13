# Apache TLS and mutual TLS

One Apache HTTP Server exposes TLS 1.3 on two ports: 8444 accepts clients without
certificates, while 8443 requires a trusted client certificate. Both serve the
same harmless marker page. This is a manual, optional lab service on AppSrv01,
not an automatically installed/running component.

Use the complete [student exercise](../../../EXERCISES/PATH/NETSEC/NETSEC-009.03/README.md).
Client code, marker content and reference captures belong in
[TESTFILES/TLS-MTLS](../../TESTFILES/TLS-MTLS/README.md).

## Start on AppSrv01

From a checkout containing both folders, run in this directory:

```bash
docker --version
docker compose version
sudo docker compose config --quiet
sudo docker compose build
sudo docker compose --profile setup run --rm cert-init
sudo chown -R "$(id -u):$(id -g)" runtime/export
sudo docker compose run --rm --no-deps apache httpd -t
sudo docker compose up -d apache
sudo docker compose ps
sudo docker compose logs --tail 30 apache
```

Build requires Internet for the official httpd image and Debian's openssl package.
The upstream base version is fixed to httpd:2.4.72-trixie; record the actual image
ID and OpenSSL version for lesson reproducibility. No image digest is claimed.
The generated CA and certificates are valid for 30 days. Changing LAB_BIND_IP
requires a new certificate set; set it before generation, for example in .env:

```text
LAB_BIND_IP=192.168.2.25
```

Use the actual AppSrv **data-network** address, not the Proxmox/GuacVM management
address. Only allow the lab client's source network to TCP8443/8444 in OPNsense
if the zone policy otherwise blocks these connections. Do not expose the ports
through a public WAN rule. No fixed container name, host networking, privileged
mode, capture service or automatic restart is needed.

Transfer only runtime/export to the student client using the lab account.
It includes ca.pem, client.pem, client-key.pem and client.p12 (password lab-only).
The CA signing key and server key remain on AppSrv; neither is needed by Wireshark.
cert-init refuses to overwrite an existing runtime certificate directory.

Apache's log field client_verify is NONE for normal TLS and SUCCESS for successful
mTLS, with client_cn=lab-client. Failed TLS handshakes need not produce an HTTP
access-log row; check stderr/error logs and the packet capture too.

## Stop and reset

```bash
sudo docker compose down
```

This stops only this Compose project and preserves runtime. To repeat from fresh
identities, stop it first and rename runtime to an unused archive name with sudo.
Generate again and replace the client's copied certs and imported identity.
Never commit runtime keys or your live session.keys. This example is not a CA
service: renewal, revocation checking and application authorization are outside
its implementation and must be discussed separately.

Validation status: source/configuration checks and client behavior can be checked
without a container engine. Call the stack lab-tested only after actually running
the build, Apache config check and three acceptance requests on the lab VMs.
Linux Docker acceptance is reproducible with
`bash INSTALLFILES/tests/tls_mtls/apache-acceptance.sh` from the repository root;
CI runs this in a temporary project and removes its own containers/files.
The Python TLS regression uses the test-only cryptography package and runs as
`python INSTALLFILES/tests/tls_mtls/smoke_client.py`.

References: [official image](https://hub.docker.com/_/httpd),
[SSLVerifyClient](https://httpd.apache.org/docs/2.4/mod/mod_ssl.html#sslverifyclient),
[Wireshark TLS](https://wiki.wireshark.org/TLS).

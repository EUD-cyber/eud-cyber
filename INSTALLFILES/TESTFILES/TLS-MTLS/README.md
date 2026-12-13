# TLS / mTLS student files

Use the [complete exercise](../../../EXERCISES/PATH/NETSEC/NETSEC-009.03/README.md).
The [Apache Compose server](../../DOCKERFILES/TLS-MTLS/README.md) is deliberately
kept under DOCKERFILES.

- client.py: Python 3.10+ standard-library client. It validates the server's CA
  and name, logs TLS 1.3 session secrets, and imports an identity into its own
  client-identity folder. No third-party Python package is required.
- site/index.html: the Apache response marker, CYBERLAB-TLS-MTLS.
- tls-flow.png / mtls-flow.png: conceptual full TLS 1.3 handshakes.

Record your own traffic from the Apache lab. No generated keys, session logs or
key-bearing packet captures are supplied through Git; stream and packet numbers
depend on your recording. The instructor's earlier local Node.js demonstration
is a separate package and remains independent of this Apache exercise.

The client uses a sibling certs directory supplied by the instructor's running
lab: ca.pem, client.pem and client-key.pem. A client.p12 bundle is also generated
for the optional Firefox exercise. These are generated per lab, not downloaded
as reusable private keys from Git. No CA or server private key is distributed.

Download the whole sparse checkout as described in the exercise, or fetch this
client file on Kali (choose the published reviewed revision before class):

```bash
curl -fL --retry 3 https://raw.githubusercontent.com/EUD-cyber/eud-cyber/main/INSTALLFILES/TESTFILES/TLS-MTLS/client.py -o client.py
```

Run python3 client.py tls, then python3 client.py mtls (expected rejection),
python3 client.py import, and python3 client.py mtls (expected HTTP200).
Optional --host overrides the server IP; --name overrides the expected certificate
identity; --no-cert ignores the imported identity for a negative control.

The application writes session.keys, suitable for Wireshark's TLS keylog preference.
This is different from client-key.pem, which proves client identity. A server
RSA private key alone cannot decrypt TLS 1.3. A capture may still decrypt if
Wireshark already has a matching local keylog configured. Clear that preference
before comparing encrypted and decrypted views, and keep your recordings private.

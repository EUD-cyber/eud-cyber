# Wireshark — offline and live

## Investigation subpages

- [Plaintext authentication](PLAINTEXT/README.md): requests, exposed credentials and outcome evidence.
- [Injection attempts](INJECTION/README.md): payload, endpoint and actual response.
- [Access control](ACCESS-CONTROL/README.md): intended policy versus observed access.
- [Misconfiguration/probing](MISCONFIGURATION/README.md): exposures versus attempted enumeration.
- [Scanning](SCANNING/README.md): SYN patterns, replies and evidence limits.

These pages use the supplied capture or a deliberately generated lab capture.
The saved capture's addresses/ports may differ from the live VM plan; derive
them from packets rather than substituting current LAN addresses into evidence.

Kali's `~/Desktop/wireshark` contains training captures. The source
[WIRESHARK folder](../../INSTALLFILES/TESTFILES/WIRESHARK) includes
`owasp_top5_lab_traffic.pcap`, `rsasnakeoil2.cap` and its training key.
For missing material:

```bash
mkdir -p ~/Desktop/wireshark
cd ~/Desktop/wireshark
BASE=https://raw.githubusercontent.com/EUD-cyber/eud-cyber/main/INSTALLFILES/TESTFILES/WIRESHARK
for file in owasp_top5_lab_traffic.pcap rsasnakeoil2.cap rsasnakeoil2.key; do
  curl -fL --retry 3 "$BASE/$file" -o "$file"
done
```

Open a PCAP in Wireshark, identify endpoints/protocols and follow a TCP stream.
Start with `arp`, `icmp`, `dns` and `http` display filters. A supplied legacy RSA
key is not a general way to decrypt modern TLS sessions.

For live traffic, follow the [Packet Capture guide](../../INSTALLFILES/CAPTURE/README.md):
select a source port, start mirroring, capture on `mirror0`, generate known
traffic, then stop. Compare Kali01/Ethernet4 with Wazuh/Ethernet32; OT-SRV01 uses
Ethernet72. Uploaded/saved capture files have their own acceptance test. Document
source, direction, time window and packet counts before drawing conclusions.

## Further exercises

[TLS session-key analysis](TLS-SESSION-KEYS/README.md) compares encrypted metadata with authorized decryption of a disposable lab session.

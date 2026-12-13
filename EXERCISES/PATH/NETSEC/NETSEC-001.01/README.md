# NETSEC-001.01 · Wireshark — offline and live

**Exercise code:** NETSEC-001.01 · **Difficulty:** 01 — Easy.

## Lab requirements

- Kali01/02 with desktop Wireshark and the training capture for offline work.
- Optional live capture needs a lab target. The portal viewer additionally needs GuacVM with Wireshark and SONiC/MIRROR; ordinary OVS alone does not provide that viewer.

## CyberLab preparation

### Required components and network

Kali01/02 with desktop Wireshark is sufficient for offline analysis; a live target VM, SONiC or Wazuh is not required. The alternative portal viewer requires Single GuacVM with Wireshark plus the prepared SONiC/MIRROR setup; ordinary OVS mode does not imply a Packet Capture viewer.

### Setup before starting

Check `wireshark --version` and the files in `~/Desktop/wireshark`. If the training capture is missing, fetch it on Kali: `mkdir -p ~/Desktop/wireshark` then `curl -fL --retry 3 https://raw.githubusercontent.com/EUD-cyber/eud-cyber/main/INSTALLFILES/TESTFILES/WIRESHARK/owasp_top5_lab_traffic.pcap -o ~/Desktop/wireshark/owasp_top5_lab_traffic.pcap`. Work on a copy. Do not start a live attack to answer an offline-PCAP question.

### Ready check and reset

Open the file and verify packets, capture time and actual endpoints. For live capture only, select the intended source port and direction, start mirroring, capture on mirror0 and prove visibility with known traffic. Stop mirroring/recording afterwards; retain the unmodified source capture.

## Investigation subpages

- [Plaintext authentication](../../LOG/LOG-005.01/README.md): requests, exposed credentials and outcome evidence.
- [Injection attempts](../../LOG/LOG-006.02/README.md): payload, endpoint and actual response.
- [Access control](../../LOG/LOG-007.04/README.md): intended policy versus observed access.
- [Misconfiguration/probing](../../LOG/LOG-008.02/README.md): exposures versus attempted enumeration.
- [Scanning](../../LOG/LOG-009.02/README.md): SYN patterns, replies and evidence limits.

These pages use the supplied capture or a deliberately generated lab capture.
The saved capture's addresses/ports may differ from the live VM plan; derive
them from packets rather than substituting current LAN addresses into evidence.

Kali's `~/Desktop/wireshark` contains training captures. The source
[WIRESHARK folder](../../../../INSTALLFILES/TESTFILES/WIRESHARK) includes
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

For live traffic, follow the [Packet Capture guide](../../../../INSTALLFILES/CAPTURE/README.md):
select a source port, start mirroring, capture on `mirror0`, generate known
traffic, then stop. Compare Kali01/Ethernet4 with Wazuh/Ethernet32; OT-SRV01 uses
Ethernet72. Uploaded/saved capture files have their own acceptance test. Document
source, direction, time window and packet counts before drawing conclusions.

## Further exercises

[TLS session-key analysis](../NETSEC-006.04/README.md) compares encrypted metadata with authorized decryption of a disposable lab session.

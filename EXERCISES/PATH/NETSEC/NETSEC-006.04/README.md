# NETSEC-006.04 · TLS analysis with session keys

**Exercise code:** NETSEC-006.04 · **Difficulty:** 04 — Medium / hard.

## Lab requirements

- Kali01/02 with Wireshark and a session-key-log-capable browser; AppSrv01/VulnSrv with a running HTTPS service.
- OPNsense; OVS or SONiC with the required lab LANs. Capture on the client; the optional portal viewer needs GuacVM with Wireshark and SONiC/MIRROR.

## CyberLab preparation

### Required components and network

Kali01/02 with desktop Wireshark is sufficient for offline analysis; a live target VM, SONiC or Wazuh is not required. The alternative portal viewer requires Single GuacVM with Wireshark plus the prepared SONiC/MIRROR setup; ordinary OVS mode does not imply a Packet Capture viewer.

### Setup before starting

Check `wireshark --version` and the files in `~/Desktop/wireshark`. If the training capture is missing, fetch it on Kali: `mkdir -p ~/Desktop/wireshark` then `curl -fL --retry 3 https://raw.githubusercontent.com/EUD-cyber/eud-cyber/main/INSTALLFILES/TESTFILES/WIRESHARK/owasp_top5_lab_traffic.pcap -o ~/Desktop/wireshark/owasp_top5_lab_traffic.pcap`. Work on a copy. Do not start a live attack to answer an offline-PCAP question.

### Ready check and reset

Open the file and verify packets, capture time and actual endpoints. For live capture only, select the intended source port and direction, start mirroring, capture on mirror0 and prove visibility with known traffic. Stop mirroring/recording afterwards; retain the unmodified source capture.

For the TLS extension, also prepare an HTTPS service on your own lab target, an independent browser process supporting a private keylog file and a NEW session capture. Verify a normal HTTPS request before collecting keys; the supplied historical PCAP is not that new session. Keep key logs private and remove the preference afterwards.

[Exercise library](../../../README.md)

## Purpose and preparation

Use Wireshark on Kali and a browser capable of exporting TLS session secrets.
Choose a private HTTPS lab endpoint and a new disposable browser profile. Capture
the client's traffic locally, or use the [capture guide](../../../../INSTALLFILES/CAPTURE/README.md)
with the correct source port. This exercise does not require disabling TLS.

Use the [Wireshark TLS reference](https://wiki.wireshark.org/TLS). Session-key
logging depends on the application's TLS library. A server RSA private key
alone cannot decrypt TLS 1.3 or ephemeral (EC)DHE sessions. The supplied legacy
`rsasnakeoil2` capture is a different exercise, not a substitute for this test.

## Tasks

1. Record browser/Wireshark versions, endpoint, capture interface and UTC time.
   Start capture before opening a fresh connection, including its handshake.
2. Launch a separate browser process with a private keylog path. For a supporting
   Firefox installation on Kali, an example is:

   ```bash
   mkdir -p ~/cyberlab-tls/profile
   chmod 700 ~/cyberlab-tls
   SSLKEYLOGFILE="$HOME/cyberlab-tls/session.keys" \
     firefox --no-remote --profile "$HOME/cyberlab-tls/profile"
   ```

   Browse only the private exercise endpoint. Verify the keylog file is nonempty;
   stop and diagnose library/process support if it is absent. Do not assume an
   already running browser inherited the environment variable.
3. Stop and save the capture. Before configuring secrets, inspect endpoints,
   handshake, negotiated version and visible metadata. Distinguish visible DNS
   or SNI from encrypted application content; visibility depends on the protocol.
4. In Wireshark's TLS preferences set the `(Pre)-Master-Secret log filename` to
   your keylog file. Reopen/reload the capture and compare decrypted HTTP/HTTP2
   content. Follow the same stream before/after and record a harmless test marker.
5. Clear the keylog preference and reopen the original capture. Explain why a
   pcapng containing embedded secrets would behave differently. Do not embed
   secrets in a shared capture unless that is explicitly part of the exercise.
6. If using Docker-Wireshark, a local Kali path is not a container path. The portal
   PCAP uploader does not upload TLS keylogs. Use local Kali Wireshark, or have the
   instructor explicitly provision the matching secret file in the container.

## Evidence and cleanup

Submit before/after protocol observations, a sanitized request marker and an
explanation of the required secrets. Do not submit unrelated session keys or
personal browsing. Close the disposable browser, clear the TLS preference,
remove its temporary profile/keylog and verify normal browsing no longer writes
keys. The environment variable above applies only to that launched process.

An offline alternative is a matched training capture/keylog pair from the
[IU TLS folder](https://github.com/alexandrainst/IU-kursus/tree/main/Kursus-2/Wireshark-TLS).
Select and record the actual matching files; do not combine arbitrary keys and
captures. Missing handshake, unmatched secrets or the wrong capture interface
are diagnostic outcomes rather than evidence of broken encryption.

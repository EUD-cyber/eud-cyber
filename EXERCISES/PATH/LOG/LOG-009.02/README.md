# LOG-009.02 · PCAP investigation: network scanning

**Exercise code:** LOG-009.02 · **Difficulty:** 02 — Easy / medium.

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

Use the supplied training capture or a bounded lab capture made during the
[network mapping exercise](../../NETSEC/NETSEC-002.02/README.md).

1. Start with `tcp.flags.syn == 1 && tcp.flags.ack == 0`. Count distinct target
   ports and destinations per source during a defined time window.
2. Pair representative SYNs with SYN/ACK, RST or missing replies. Explain what
   open, closed and filtered mean in context; packet loss can also hide replies.
3. Compare retransmissions with attempts to different ports. Explain why the
   display filter alone is not a scan detector.
4. If you have T-Pot or Suricata logs for this capture, correlate timestamps and
   source/destination. Document an absent sensor event rather than inventing one.

Deliver packet counts, a bounded timeline, example handshakes and a conclusion
with limitations. Stop live capture/scanning when finished.

Source inspiration: [IU PCAP bonus](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-4/dag-1/detect-and-response-wireshark.md).

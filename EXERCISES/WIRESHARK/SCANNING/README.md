# PCAP investigation: network scanning

Use the supplied training capture or a bounded lab capture made during the
[network mapping exercise](../../NETWORK/README.md).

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

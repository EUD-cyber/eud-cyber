# LOG-008.02 · PCAP investigation: information exposure and probing

**Exercise code:** LOG-008.02 · **Difficulty:** 02 — Easy / medium.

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

Open the supplied training PCAP using [these instructions](../../NETSEC/NETSEC-001.01/README.md).

1. Find requests probing configuration, backup, diagnostic or product-specific
   paths. Record the observed paths rather than assuming they exist.
2. Compare200/403/404 responses and inspect content. Does any response reveal
   actual configuration or version information, or merely a default page?
3. Group requests by client and time. Distinguish automated enumeration from a
   confirmed vulnerable component. A product-looking path does not prove that
   the product is installed; a banner does not prove a CVE is exploitable.
4. Propose a hardening action and a specific retest for a demonstrated exposure.

Deliver three findings/attempts with packet evidence, confidence and missing
context. Preserve the original PCAP. Compare with [SBOM analysis](../../APPSEC/APPSEC-004.03/README.md)
to understand how network observations and component inventory differ.

Source inspiration: [IU Detect and Response, tasks4–5](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-4/dag-1/detect-and-response-wireshark.md).

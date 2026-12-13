# LOG-006.02 · PCAP investigation: injection attempts

**Exercise code:** LOG-006.02 · **Difficulty:** 02 — Easy / medium.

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

Open the provided `owasp_top5_lab_traffic.pcap`; see [setup](../../NETSEC/NETSEC-001.01/README.md).
This is offline analysis, not a request to send payloads to public services.

1. Filter `http`, inspect request URIs and relevant form/JSON bodies, and locate
   input resembling SQL or script syntax. Decode URL-encoded characters before
   deciding what the application received.
2. Record source/destination, TCP stream, endpoint, parameter and payload.
3. Pair each suspected attempt with its response. Separate unusual syntax,
   attempted exploitation and demonstrated effect; a status200 alone proves
   neither a vulnerability nor a successful compromise.
4. Compare a normal request to the same endpoint. What evidence would an analyst
   need from the application/WAF logs to strengthen the conclusion?

Deliver at least two annotated packet examples and confidence/limitations for
each. Keep the original PCAP unchanged. Continue with the live
[WAF comparison](../../APPSEC/APPSEC-002.03/README.md).

Source inspiration: [IU Detect and Response, task2](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-4/dag-1/detect-and-response-wireshark.md).

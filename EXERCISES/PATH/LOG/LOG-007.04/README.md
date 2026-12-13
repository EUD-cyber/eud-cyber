# LOG-007.04 · PCAP investigation: access control

**Exercise code:** LOG-007.04 · **Difficulty:** 04 — Medium / hard.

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

Use the training PCAP from [the Wireshark exercise](../../NETSEC/NETSEC-001.01/README.md).

1. Find requests for administrative/internal resources. Group them by client
   and TCP stream rather than assuming every suspicious path is an incident.
2. Compare request authentication/session material and HTTP response codes.
3. Inspect response bodies where available. Distinguish an actual admin resource
   from a generic SPA page, redirect, error page or unsuccessful request.
4. Explain what you would need to know about intended roles/permissions before
   calling the behavior broken access control. A hidden URL is not an access policy.

Deliver a request/response table with packet numbers, resource, observed result,
expected policy and any unresolved evidence. Do not infer the actor's real-world
identity from an IP address alone. Preserve the capture.

Source inspiration: [IU Detect and Response, task3](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-4/dag-1/detect-and-response-wireshark.md).

# LOG-005.01 · PCAP investigation: plaintext authentication

**Exercise code:** LOG-005.01 · **Difficulty:** 01 — Easy.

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

Use the supplied `owasp_top5_lab_traffic.pcap` on Kali's Desktop/wireshark, or
upload it to the capture-enabled portal. See [download/setup](../../NETSEC/NETSEC-001.01/README.md).
Work on the provided training capture; these credentials are exercise data.

1. Establish capture start/end, endpoints and relevant TCP ports.
2. Filter `http.request.method == "POST"`. Locate authentication requests;
   if HTTP is not decoded, inspect the stream and consider Decode As for the
   actual application port.
3. Follow the TCP stream. Identify request method, endpoint, content type and
   whether username/password material is visible.
4. Match the response. Does the capture prove a successful login, an attempted
   login, or only an exposed secret? State the limit of your evidence.
5. Explain how TLS changes visibility and which metadata remains observable.

Deliver packet numbers, endpoints, a redacted stream excerpt and a mitigation.
Close the capture without modifying the original. Do not treat a legacy RSA
training key as a general method for decrypting modern TLS.

Source inspiration: [IU Detect and Response, task1](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-4/dag-1/detect-and-response-wireshark.md).

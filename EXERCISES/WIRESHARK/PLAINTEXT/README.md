# PCAP investigation: plaintext authentication

Use the supplied `owasp_top5_lab_traffic.pcap` on Kali's Desktop/wireshark, or
upload it to the capture-enabled portal. See [download/setup](../README.md).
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

# PCAP investigation: injection attempts

Open the provided `owasp_top5_lab_traffic.pcap`; see [setup](../README.md).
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
[WAF comparison](../../WEB-WAF-DVWA/README.md).

Source inspiration: [IU Detect and Response, task2](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-4/dag-1/detect-and-response-wireshark.md).

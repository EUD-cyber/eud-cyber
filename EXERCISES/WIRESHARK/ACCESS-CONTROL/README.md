# PCAP investigation: access control

Use the training PCAP from [the Wireshark exercise](../README.md).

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

# PCAP investigation: information exposure and probing

Open the supplied training PCAP using [these instructions](../README.md).

1. Find requests probing configuration, backup, diagnostic or product-specific
   paths. Record the observed paths rather than assuming they exist.
2. Compare200/403/404 responses and inspect content. Does any response reveal
   actual configuration or version information, or merely a default page?
3. Group requests by client and time. Distinguish automated enumeration from a
   confirmed vulnerable component. A product-looking path does not prove that
   the product is installed; a banner does not prove a CVE is exploitable.
4. Propose a hardening action and a specific retest for a demonstrated exposure.

Deliver three findings/attempts with packet evidence, confidence and missing
context. Preserve the original PCAP. Compare with [SBOM analysis](../../SBOM/README.md)
to understand how network observations and component inventory differ.

Source inspiration: [IU Detect and Response, tasks4–5](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-4/dag-1/detect-and-response-wireshark.md).

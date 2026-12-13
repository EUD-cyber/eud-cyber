# Wireshark protocol analysis roadmap

## Direction

Expand separately selectable packet-analysis exercises, from basic observation
to troubleshooting and security investigation. OSPF is the current delivery;
the other topics below are planned candidates, not completed exercises. Official
subjects and learning objectives take priority over reproducing an external
course. IU material is an optional source of examples, not a completion target.

Each exercise needs real protocol exchanges captured in an isolated synthetic
lab with substantial normal background traffic, individually downloadable
PCAP/PCAPNG files in Git, an English student README and a complete Danish Notion
counterpart. Include prerequisites, short lab requirements, download/hash checks,
filters, frame-based evidence, limitations and cleanup. Add it to the relevant
learning paths and keep `Kontrolleret: Nej` until instructor verification.

## Candidate topics

| Topic | Independently assessable analysis | Capture environment needed | State |
|---|---|---|---|
| OSPFv2 | Hello/adjacency, MD5, area/subnet faults, LSA 1–5, stub/NSSA and Type 7 translation | Five isolated FRR routers with HTTP/HTTPS/DNS/ICMP/TCP background | Current five-exercise delivery: NETSEC-010.02–NETSEC-014.05 |
| HTTPS / TLS 1.3 | Handshake, trust failure and client identity; metadata versus decrypted application evidence | Controlled HTTPS/mTLS endpoint and a matched optional session-key log | Planned offline capture tasks; extend the existing live TLS/mTLS exercises without duplicating them |
| DHCPv4 | Discover/Offer/Request/Ack, renewals, NAK and an intentionally missing reply | Isolated DHCP server/client and a correct capture point before address assignment | Planned |
| DNS | Successful lookup, NXDOMAIN, caching and UDP-to-TCP fallback | Controlled resolver/authoritative server; recorded known queries and responses | Planned |
| TCP | Handshake/close, retransmission, duplicate ACKs, reset and receive-window limits | Two controlled endpoints plus reproducible delay/loss; distinguish capture loss/offload | Planned |
| ARP / ICMP | Resolution, gateway reachability, duplicate address symptoms and bounded path diagnosis | Isolated Ethernet segment with deliberately controlled faults | Planned; complement existing live ARP task |
| QUIC / HTTP/3 | UDP-based secure transport, visible handshake metadata and comparison with HTTPS over TCP | Confirmed HTTP/3-capable client/server and matching Wireshark dissector | Planned; verify tool support before promising capture or decryption |
| IPv6 / NDP / DHCPv6 | Router solicitation/advertisement, neighbor discovery, SLAAC versus DHCPv6 | Isolated IPv6-capable router/client network and deliberate capture visibility | Planned; environment readiness must be established first |
| RADIUS | Access-Request/Accept/Reject versus Accounting Start/Interim/Stop; authentication and accounting evidence limits | Existing isolated RADIUS fixture, with explicit capture point and synthetic identities | Planned offline extension; build on the current accounting exercise |
| OT MQTT / Modbus TCP | Ordinary telemetry versus a bounded control change, connection/session evidence | Existing OT simulators and known benign baseline, no physical plant required | Later candidate, linked to the OT path |

QUIC uses UDP and HTTP/3 maps HTTP over QUIC; it is not another TCP stream.
See [RFC 9000](https://www.rfc-editor.org/rfc/rfc9000) and
[RFC 9114](https://www.rfc-editor.org/rfc/rfc9114) for the protocol boundary.

## Curriculum and environment gates

Map only the tasks actually described to exact Hx/subject/goal pairs. Network
monitoring, topology interpretation and a bounded security audit may justify
partial alignment; protocol depth alone does not. Use **Extra exercise** when
no direct link can be justified. Path membership never creates a goal claim.

Students should normally be able to analyse supplied files offline with Kali
and desktop Wireshark. Generation may need additional services, but those are
not automatically student prerequisites. Report a missing environment capability
before developing a task that relies on it, and propose the corresponding lab
update. Windows is not installed by default; declare manual installation when
an eventual exercise actually depends on a Windows client or server.

The mobile lab remains a later capability track. Do not silently add mobile/MDM
requirements to these offline tasks. The previously discussed next-eight
exercise batch remains pending the user's explicit go-ahead. This roadmap is
planning authority only; it does not authorise implementing every candidate.

No new exercise codes are reserved for these candidates. Allocate the next
permanent area number only when creating the actual exercise. No deadline,
owner, complete curriculum coverage or classroom verification is assumed.

## Future roadmap structure

Consider one subdirectory per agreed learning path, with a small shared index
linking to each path's plans instead of one large roadmap. This is a future
structure change, not a move performed by the current OSPF delivery. Keep one
canonical exercise folder per task even when it belongs to multiple paths.
When moving any existing material, update Git links, metadata/progression,
Guacamole overview/path links, Notion links and source references together,
then run link validation and browser navigation tests. Retain redirects or
explicit old-path references where external classroom links would otherwise
break. Do not silently change permanent exercise codes during a folder move.

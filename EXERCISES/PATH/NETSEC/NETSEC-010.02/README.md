# NETSEC-010.02 · OSPF: from Hello to adjacency

**Exercise code:** NETSEC-010.02 · **Difficulty:** 02 — Easy / medium.

## Lab requirements

- Kali01/02 with desktop Wireshark; alternatively an existing Windows/Linux computer with Wireshark for offline files.
- No live router, Wazuh, Windows VM, SONiC or capture mirror is required. Optional regeneration needs a separate Linux VM with Docker Compose, Python 3 and TShark.

## CyberLab preparation

### Components and tools

Use Kali desktop Wireshark for saved files, with no live target or mirror. Check
`wireshark --version`, `curl --version` and `python3 --version`. If Wireshark is
missing on Kali, install with `sudo apt update` then `sudo apt install wireshark`.
On an existing Windows computer, use the official Wireshark installer; Npcap is
only needed for live capture, not opening these files. Do not install a Windows
VM solely for this offline task. Keep router regeneration on a separate Linux VM.

### Download and ready check

Run the following on Kali. A teacher may provide the same files on USB instead.
For a repeatable class, replace `main` in the URL with the reviewed Git commit.
The hash check detects a damaged/mismatched download; it is not a trusted digital
signature. Use a fresh folder or keep prior files from the same revision.

```bash
mkdir -p ~/cyberlab-ospf && cd ~/cyberlab-ospf
base=https://raw.githubusercontent.com/EUD-cyber/eud-cyber/main/INSTALLFILES/TESTFILES/OSPF-PACKET-WIRESHARK
curl -fL --retry 3 "$base/manifest.json" -o manifest.json
for file in 01-branch.pcapng; do
  curl -fL --retry 3 "$base/$file" -o "$file" || exit 1
done
python3 - <<'PY'
import hashlib, json
from pathlib import Path
manifest=json.loads(Path('manifest.json').read_text())
entries={item['file']:item for item in manifest['captures']}
for path in sorted(Path('.').glob('*.pcapng')):
    assert path.name in entries, path.name
    assert hashlib.sha256(path.read_bytes()).hexdigest()==entries[path.name]['sha256'], path.name
    print('SHA256 OK', path.name)
PY
```

Open the required file in Wireshark and confirm nonzero packets, valid IPv4/OSPF
and normal HTTP/TLS/ICMP/DNS traffic. Set TCP checksum validation aside if the
capture reflects checksum offload; do not label it an attack without evidence.
No CyberLab data/OOBM change, live target, service start or private-key import is
needed. Optional regeneration is documented in the OSPF Compose README.

### Reset

Preserve original downloads and hashes; save notes/screenshots separately. Close
the offline files when finished. If you chose regeneration, its script tears
down its own isolated Compose project; follow its README if interrupted.

## Files in this exercise

| File | OSPF content |
|---|---|
| `01-branch.pcapng` | Area 10 without authentication: Hello, DR/BDR election, adjacency/database exchange and LSA types 1–5. |

Every file also contains **normal traffic**, generated while OSPF runs:
HTTP on TCP/80 (`/health`, `/orders`, `/help`), HTTPS/TLS on TCP/443
(`/api/inventory`, encrypted), DNS queries/replies for `training-web.lab` on
UDP/53, ICMP Echo request/reply, and a TCP echo service on port 9000. R2
10.210.0.2 communicates with web server 10.210.10.100 through R1, so both
capture points see these conversations. ARP resolution is additionally present
in the branch files; it is absent from the supplied backbone files.
Normal non-OSPF traffic is the majority. Use `!ospf`, `http`, `tls`, `dns`,
`icmp` and `tcp.port == 9000` to inspect it. HTTPS is carried inside TLS/TCP;
these protocol counts overlap. A working background conversation does not
prove that a failed R1/R3 adjacency succeeded.

## Prerequisites and progression

**Knowledge:** IPv4 subnetting, router/interface addresses, and basic Wireshark display filters.

**Complete first:** None.

**Recommended:** [NETSEC-001.01 · Wireshark: offline and live](../NETSEC-001.01/README.md)

**Next:** [NETSEC-011.03 · OSPF: audit MD5 authentication](../NETSEC-011.03/README.md)

## Placement and learning path

**Path:** Networks and network security. The following tasks support **partial** curriculum practice, not full goal achievement.

- **H3 · Network Security 1 · goals 5, 8:** Label an observed topology, explain ABR availability and propose neighbor-down monitoring with explicit packet-evidence limits. [Curriculum source](https://cyber-otter-be5.notion.site/429b5effe0a8802c8be2c66c5dd518c0).
- **H4 · Network Security 1 · goals 5, 8:** Label an observed topology, explain ABR availability and propose neighbor-down monitoring with explicit packet-evidence limits. [Curriculum source](https://cyber-otter-be5.notion.site/429b5effe0a880d7a052e6f71344a831).

## Capture context

These are real OSPFv2 exchanges between FRR routers in an isolated synthetic lab.
Each file also contains benign HTTP, HTTPS/TLS, TCP echo, ICMP and DNS traffic.
OSPF uses IP protocol **89**, not a TCP/UDP port. MD5 authenticates routing
messages; it does not encrypt the OSPF contents. No TLS key or session secrets
are needed for these tasks; HTTPS application content remains encrypted.

```text
R3 (3.3.3.3) --+                         +-- R5 (5.5.5.5)
R4 (4.4.4.4) --+-- R1 -- area 0 -- R2 --+   area 20
web .100 -----+   ABR             ABR
 area 10 LAN
10.210.10.0/24    10.210.0.0/24       10.210.20.0/24
```

R1 has branch .1 and backbone .1; R2 backbone .2 and remote .2; R3 branch .3,
R4 branch .4 and R5 remote .5. Router IDs are identifiers, not these interface
addresses. Each router also advertises 172.20.0.N/32. The external test prefixes
are 198.51.100.0/24 behind R3 where allowed and 203.0.113.0/24 behind R5.
R4 is not activated in failed-adjacency cases. A faulty case can deliberately
change R3's area or interface addressing; use the packet evidence.

`branch` is R1's Ethernet interface on area 10; `backbone` is R1's area 0
interface. **The two interfaces are not the same observation point.** Each
scenario is a fresh run, so compare offsets from that file's first packet,
not absolute timestamps between scenarios. The lab accelerates Hello/Dead
timers to **2/8 seconds**; these are configured lab values, not default timers.

## Wireshark steps

1. Use **File > Open** to open the named pcapng; no live capture is necessary.
   Clear the display filter. Under **Statistics > Protocol Hierarchy**, identify
   the background protocols and record total packets. HTTP and TCP overlap;
   protocol counts are not mutually exclusive traffic categories.
2. Enter `ospf` in the display-filter bar. Expand **Internet Protocol Version 4**
   and **OSPF** in Packet Details. Record frame numbers and source/destination.
   A display filter hides packets; it does not delete them from the file.
3. Use `ospf.msg == 1` for Hello; values 2/3/4/5 mean Database Description,
   Link State Request, Link State Update and Link State Acknowledgment.
   Use `ospf.msg == 4 && ospf.lsa == 5` for updates containing a Type 5 LSA.
   **OSPF packet type 5 is not LSA type 5.**
4. Right-click a relevant Packet Details field > **Apply as Column** for Area ID,
   Router ID or Hello fields. Use **View > Time Display Format > Seconds Since
   Beginning of Capture** for an exchange timeline. Fields inside one packet
   may occur repeatedly; inspect the individual LSA subtree, not just a column.
5. Clear `ospf`; compare `http`, `tls`, `icmp`, `dns`, `tcp.port == 9000` and
   `!ospf`. Select an ordinary HTTP packet > **Follow > TCP Stream** and clear
   the stream filter afterwards. OSPF has no TCP stream. Seeing normal HTTP
   does not establish that the faulty OSPF neighbor became Full.

Useful fields: `ospf.area_id`, `ospf.auth.type`, `ospf.hello.network_mask`,
`ospf.hello.hello_interval`, `ospf.hello.router_dead_interval`,
`ospf.hello.active_neighbor`, `ospf.lsa` and `ospf.lsa.id`.

## Tasks

1. Open `01-branch.pcapng` without a filter. Record total/OSPF packet counts and
   one frame each for HTTP, TLS, ICMP and DNS. Explain why filtering is needed.
2. Use `ospf.msg == 1`. Compare the first Hellos from R1 and R3: source IP,
   Router ID, area, mask, timers, priority, DR/BDR and listed neighbor IDs.
   Find when a router first lists the other's ID; explain evidence for 2-Way.
3. Track **R1 ↔ R3**, using
   `ospf && (ip.addr == 10.210.10.1 || ip.addr == 10.210.10.3)` as a starting
   filter. It also includes multicast and R4 traffic: verify sender, recipient
   and router ID before attributing a packet to that pair.
4. Make a frame/time table for Hello, initial DBD, DBD negotiation, LS Request,
   LS Update and LS Acknowledgment. Inspect DBD I/M/MS bits and sequence numbers.
   Relate observations to Down → Init → 2-Way → ExStart → Exchange → Loading →
   Full. These are router states, not a literal seven-state field in the PCAP;
   mark directly observed messages separately from inferred transitions.
5. Identify elected DR/BDR from later Hellos and relate addresses to the topology.
   Explain 224.0.0.5 versus 224.0.0.6. Explain why two DROTHER routers can stay
   2-Way on broadcast Ethernet without a fault; do not require every pair Full.
6. Draw the observed area-10 topology and annotate which router interfaces would
   need monitoring and neighbor-down alarms. Explain one availability impact of
   losing the ABR and why packets alone cannot establish its actual alarm setup.

## Submit and finish

Submit counts, a labelled topology, Hello comparison, exchange timeline with at
least six cited frames, and two limits of inferring router state from a capture.
Save display filters/notes separately; retain the original PCAP and its hash.
Close the file; no running lab service needs cleanup for offline analysis.

## Technical references and optional regeneration

- [OSPFv2 packet and neighbor rules, RFC 2328](https://www.rfc-editor.org/rfc/rfc2328).
- [NSSA and Type 7 translation, RFC 3101](https://www.rfc-editor.org/rfc/rfc3101).
- [Wireshark OSPF field reference](https://www.wireshark.org/docs/dfref/o/ospf.html).
- [Rebuild the isolated FRR captures](../../../../INSTALLFILES/DOCKERFILES/OSPF-ANALYSIS/README.md).

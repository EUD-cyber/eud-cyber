# NETSEC-014.05 · OSPF: compare stub, NSSA and totally NSSA

**Exercise code:** NETSEC-014.05 · **Difficulty:** 05 — Hard.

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
for file in 01-branch.pcapng 01-backbone.pcapng 07-branch.pcapng 07-backbone.pcapng 08-branch.pcapng 08-backbone.pcapng 09-branch.pcapng 09-backbone.pcapng 10-branch.pcapng 10-backbone.pcapng; do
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
| `01-backbone.pcapng` | The normal scenario at area 0: compare LSA origins and scope across the ABR. |
| `07-branch.pcapng` | Stub area: LSA types 1/2/3 and default; no Type 4/5 in area 10. |
| `07-backbone.pcapng` | Backbone during the stub scenario: information outside the restricted branch area. |
| `08-branch.pcapng` | Totally stub: intra-area LSAs and Type 3 default; nondefault Type 3 summaries suppressed. |
| `08-backbone.pcapng` | Backbone during totally stub: contrast its LSAs with the branch’s restricted view. |
| `09-branch.pcapng` | NSSA: intra/inter-area information and a local external prefix advertised as Type 7. |
| `09-backbone.pcapng` | NSSA backbone: the local external prefix after Type 7-to-Type 5 translation at the ABR. |
| `10-branch.pcapng` | Totally NSSA: local Type 7 retained, nondefault Type 3 suppressed, Type 3 default present. |
| `10-backbone.pcapng` | Totally NSSA backbone: translated Type 5 for comparison with the branch’s Type 7. |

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

**Knowledge:** IPv4 subnetting, router/interface addresses, and basic Wireshark display filters. OSPF Hello, Router ID, area, DR/BDR and database exchange, from experience or the recommended Hello exercise. OSPF LSA types 1–5, ABR/ASBR roles and a routing table; use the recommended LSA exercise if needed.

**Complete first:** None.

**Recommended:** [NETSEC-010.02 · OSPF: from Hello to adjacency](../NETSEC-010.02/README.md); [NETSEC-013.04 · OSPF: trace LSA types 1–5 across areas](../NETSEC-013.04/README.md)

**Next:** None.

## Placement and learning path

**Path:** Networks and network security. **Extra exercise.** Advanced OSPF area-policy and LSA-translation analysis is routing enrichment; the current security curriculum does not directly require this standalone design comparison. No Hx/subject/goal achievement is claimed.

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

1. Compare these fresh runs, opening **both capture points** for each:
   case 01 normal, 07 stub, 08 totally stub, 09 NSSA and 10 totally NSSA.
   Record observed LSA types in LS Updates, nondefault Type 3 summaries,
   Type 3 default 0.0.0.0/0, Type 4/5 and Type 7. Cite positive frame evidence;
   absence is limited to this capture point and observation window.
2. Build your own area-policy matrix. Stub areas retain intra-area LSAs and
   inter-area summaries/default but exclude Type 4/5; totally stub suppresses
   nondefault Type 3 summaries as well. These are observations to test against
   the captures, not a substitute for inspecting the individual LSA bodies.
3. Compare NSSA and totally NSSA with their stub equivalents: find the local
   external 198.51.100.0/24 advertised by R3 as Type 7. Inspect mask, P-bit,
   metric/type, Advertising Router and Forwarding Address. A Forwarding Address
   is not automatically the Advertising Router's Router ID.
4. In cases 09 and 10, correlate that prefix's **Type 7 in branch** with its
   **translated Type 5 on backbone**. Record originator, prefix/mask and metric
   from the same LSA subtree; explain ABR translation and scope. No Type 7 is
   supposed to be flooded unchanged into the backbone.
5. Inspect what happens to nondefault Type 3 summaries and the Type 3 default
   in totally NSSA. Distinguish local NSSA external routes from imported external
   routes. A default is not always Type 5; default origination depends on area
   type and configuration. Do not assume ordinary NSSA must contain a default.
6. On the supplied topology propose an area choice for a branch with no local
   redistribution, and for a branch that must redistribute one local prefix.
   Explain reduced LSDB detail, ABR/default dependency and information exposure.
   These area controls do not authenticate neighbors or replace a firewall.
7. State what a PCAP can show versus what needs `show ip ospf database`,
   `show ip route` and router configuration. Seeing an advertised prefix does
   not prove it was installed or selected for forwarding. Give a live retest
   plan without claiming to have reconfigured the shared lab.

## Submit and finish

Submit the five-area matrix, at least one referenced LSA per observed type,
two Type 7→5 prefix correlations (NSSA and totally NSSA), and two design choices
with verification limits. Keep originals unchanged; no live service needs reset.

## Technical references and optional regeneration

- [OSPFv2 packet and neighbor rules, RFC 2328](https://www.rfc-editor.org/rfc/rfc2328).
- [NSSA and Type 7 translation, RFC 3101](https://www.rfc-editor.org/rfc/rfc3101).
- [Wireshark OSPF field reference](https://www.wireshark.org/docs/dfref/o/ospf.html).
- [Rebuild the isolated FRR captures](../../../../INSTALLFILES/DOCKERFILES/OSPF-ANALYSIS/README.md).

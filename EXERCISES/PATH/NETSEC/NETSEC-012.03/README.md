# NETSEC-012.03 · OSPF: diagnose area, mask and subnet faults

**Exercise code:** NETSEC-012.03 · **Difficulty:** 03 — Medium.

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
for file in 01-branch.pcapng 04-branch.pcapng 05-branch.pcapng 06-branch.pcapng; do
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
| `04-branch.pcapng` | Area-ID mismatch: compare the two routers’ OSPF headers and failed neighbor progress. |
| `05-branch.pcapng` | Mask mismatch: /24 versus /25 in Hello on broadcast Ethernet. |
| `06-branch.pcapng` | Subnet mismatch: matching /24 masks but interface IPs in different subnets on the same Ethernet. |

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

**Knowledge:** IPv4 subnetting, router/interface addresses, and basic Wireshark display filters. OSPF Hello, Router ID, area, DR/BDR and database exchange, from experience or the recommended Hello exercise.

**Complete first:** None.

**Recommended:** [NETSEC-010.02 · OSPF: from Hello to adjacency](../NETSEC-010.02/README.md)

**Next:** [NETSEC-013.04 · OSPF: trace LSA types 1–5 across areas](../NETSEC-013.04/README.md)

## Placement and learning path

**Path:** Networks and network security. The following tasks support **partial** curriculum practice, not full goal achievement.

- **H3 · Network Security 1 · goals 5:** Diagnose failed neighbor exchanges, propose progress monitoring and distinguish packet observations from router log/state verification. [Curriculum source](https://cyber-otter-be5.notion.site/429b5effe0a8802c8be2c66c5dd518c0).
- **H4 · Network Security 1 · goals 5:** Diagnose failed neighbor exchanges, propose progress monitoring and distinguish packet observations from router log/state verification. [Curriculum source](https://cyber-otter-be5.notion.site/429b5effe0a880d7a052e6f71344a831).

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

1. Use `01-branch.pcapng` as the working baseline. Files `04-branch.pcapng`,
   `05-branch.pcapng` and `06-branch.pcapng` contain three different failures:
   wrong area, wrong interface mask and an address in another subnet on the
   same Ethernet segment. Treat the file descriptions as hypotheses: demonstrate
   each diagnosis with actual field values and frame evidence, not its label.
2. For R1 and R3 in each file record IP source, Router ID, Area ID, Hello mask,
   Hello/Dead timers, authentication type, listed neighbors and packet types.
   Useful filters: `ospf.msg == 1`, `ospf.area_id == 0.0.0.10`,
   `ospf.hello.network_mask != 255.255.255.0`, `ospf && ip.src == 10.210.11.3`.
3. Calculate the source subnet from each address/mask. Explain separately a
   mismatched Hello mask and matching masks whose interface IPs are on different
   subnets. Area ID is in the OSPF header; it is not an IP subnet number.
4. For this **broadcast Ethernet** lab, explain which acceptance condition each
   failure violates. Mask checks differ on point-to-point/virtual links; do not
   generalise these captures to every OSPF network type. Receiving a multicast
   Hello in the capture does not mean the OSPF process accepted it.
5. Make one minimal proposed correction per case, stating router/interface,
   current value, target value, expected next exchange and rollback. This is
   an offline proposal: do not run changes against the shared CyberLab switch.
6. Separate observation, diagnosis and verification. The supplied baseline
   demonstrates a working setup, **not a post-change capture of your fix**.
   State the live neighbor table, logs and new capture needed to verify it.
   Explain why unrelated HTTP/ICMP success does not prove R1/R3 adjacency.
7. Propose monitoring for repeated Hellos with no progress and describe why
   neighbor state/logs are needed before raising an authentication-specific alarm.

## Submit and finish

Submit a three-row fault matrix, paired Hello frames, subnet calculations,
minimal change/rollback proposals and verification criteria. Preserve originals,
save notes separately and close Wireshark. No topology change is required.

## Technical references and optional regeneration

- [OSPFv2 packet and neighbor rules, RFC 2328](https://www.rfc-editor.org/rfc/rfc2328).
- [NSSA and Type 7 translation, RFC 3101](https://www.rfc-editor.org/rfc/rfc3101).
- [Wireshark OSPF field reference](https://www.wireshark.org/docs/dfref/o/ospf.html).
- [Rebuild the isolated FRR captures](../../../../INSTALLFILES/DOCKERFILES/OSPF-ANALYSIS/README.md).

# Correlate a lab incident timeline

[Exercise library](../README.md)

## Purpose and preparation

Build an evidence-based timeline from fresh, controlled lab activity. Use Kali
or MrNobody, VulnSrv01, a lab web service, Wazuh and optionally AppSrv01 Suricata.
Complete the [log chain](../WAZUH-LOG-CHAIN/README.md),
[web proxy](../WEB-PROXY/README.md) and [capture](../WIRESHARK/README.md) preparation.
Each sensor must actually see the selected traffic. Mirroring one switch port
does not automatically expose every LAN or every stage of this exercise.

Record actual LAN addresses, agent IDs, clocks, UTC offsets and configured log
inputs. Choose a unique exercise marker, such as `timeline-team1-01`, and a
ten-minute observation window. Do not import the repository's historical 4.x
log dataset into the current 5.x deployment without adapting and validating it.

## Tasks

1. Start a scoped capture and the required web service. Record a quiet baseline.
2. From the client scan only the selected server and two instructor-approved
   service ports. Save the command, output and UTC time; a scan is an observation,
   not proof that the service was exploited.
3. Request an ordinary web page and a nonexistent URL containing your marker.
   Save HTTP status and find both requests in the web access log.
4. Make one failed SSH login and one successful lab login to VulnSrv01. Run
   `sudo /usr/bin/true` in the successful session. Record each action's UTC time.
5. Locate the corresponding packets, local logs, Wazuh documents and any
   Suricata events. Discover actual 5.x fields from documents. An unalerted
   access-log request may need a configured input before it appears in Wazuh.
6. Join evidence by time, source/destination, user and marker. Identify uncertainty
   from clock offsets, NAT, encrypted SSH, ingestion delay and missing sensors.
7. Give another student only the evidence. Ask them to reconstruct the sequence,
   separating confirmed actions, hypotheses and unsupported conclusions.

## Evidence and cleanup

Submit a table with UTC time, action, actor, target, sensor, document/packet
reference and confidence. Include at least one event visible locally but absent
from a sensor, with a reason or a concrete next diagnostic step. Preserve raw
evidence as well as screenshots. Stop capture/mirroring and temporary services;
remove exercise markers only after exporting relevant logs.

Source inspiration: [IU endpoint and log analysis](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-4/dag-1/endpoint-security-log-analyse.md).

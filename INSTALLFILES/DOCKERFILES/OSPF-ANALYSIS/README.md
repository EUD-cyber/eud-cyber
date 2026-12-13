# Reproduce the OSPF analysis captures

Students can analyse the [supplied captures](../../TESTFILES/OSPF-PACKET-WIRESHARK/README.md)
offline. This optional lab produces new captures from five real FRRouting
routers and one benign traffic server. It is not required for the analysis
exercises and does not change CyberLab's OVS/SONiC switching configuration.

## Requirements

Use a separate Linux VM such as AppSrv01 with Docker Engine and the Compose
plugin, Python 3, TShark/editcap, Git, approximately 2 CPU cores, 4 GB RAM and
4 GB free disk. These are suggested resources, not guaranteed maximum usage.
Check that 10.210.0.0/24, 10.210.10.0/24 and 10.210.20.0/24 do not overlap its
existing Docker networks. Rootful Docker access is required for router network
capabilities. Run these commands on the guest VM, not the Proxmox host.

On an Ubuntu/Debian guest with Docker already installed:

```bash
sudo apt update
sudo apt install -y git python3 tshark
docker version
docker compose version
tshark --version
editcap --version
```

If your account does not have Docker access, use `sudo` for the generator;
do not make the Docker socket world-writable. Install Docker/Compose using
the [official Linux instructions](https://docs.docker.com/engine/install/)
when missing. No Windows VM or mobile component is required.

## Generate, capture and verify

Clone a reviewed revision into a new directory. The generator needs the whole
fixture and test script, so downloading `compose.yaml` alone is not sufficient.

```bash
git clone https://github.com/EUD-cyber/eud-cyber.git ospf-training
cd ospf-training
# For a repeatable lesson: git checkout <reviewed-commit>
python3 INSTALLFILES/tests/ospf/generate.py --output /tmp/ospf-training-captures
```

For a short run, append `--cases 1` or `--cases 2 3`. Use a fresh output directory
when changing revisions/case selections. Allow approximately 10–20 minutes for
all cases, depending on image download and VM performance. The terminal prints
CASE/PASS for every scenario; a failed assertion is a failed generation, not a
usable complete data set. `manifest.json` is written only after a successful run.

The script builds the image, starts/configures each fresh topology, waits for
backbone neighbors, starts tcpdump **before** activating the branch, generates
ordinary background traffic, exports pcapng and checks it with TShark. It keeps
neighbor/database/route/configuration snapshots for the instructor and destroys
that scenario's containers/networks after the capture. The default complete run
creates **10 scenarios and 15 pcapng files**.

`docker compose up` alone only starts empty FRR daemons and benign services;
the generator applies the per-scenario routing configuration. The explicit
Hello/Dead intervals are **2/8 seconds**, not the usual default timer values.

## Topology and scope

```text
R3 --+                           +-- R5
R4 --+-- R1 ----- R2 ------------+
web -+   ABR     ABR
area 10  | area 0 | area 20
```

Docker networks are `internal: true`, with no published host ports or host
network mode. Gateway .254 on each bridge avoids the routers' .1/.2 addresses.
Router IDs are 1.1.1.1 through 5.5.5.5. R1 connects branch 10.210.10.1/24 to
backbone 10.210.0.1/24; R2 uses backbone .2 and remote 10.210.20.2/24. R3/R4
use branch .3/.4; R5 uses remote .5. The benign server uses branch .100.
The deliberately wrong-subnet case changes R3 to 10.210.11.3/24.

The public teaching key `LabOspfMD5Key` and the deliberately wrong key
`WrongOspfKey` are not production credentials. TLS uses an ephemeral server
private key inside the web container; that private key is never exported.
Only its public certificate is copied to the traffic client for HTTPS trust.
HTTP/HTTPS, DNS, ICMP and TCP echo are real exchanges between lab containers,
not externally captured users' traffic. Captures contain no TLS session secrets.

## Files and validation

`manifest.json` records pcapng names, sizes, SHA-256 hashes and capture points.
`instructor-validation.json` records actual neighbor state and packet analysis.
The committed `validation-report.json` is the report for the supplied student
files. Recheck those without Docker using
`python3 INSTALLFILES/tests/ospf/verify.py` from the repository root with TShark
and editcap on PATH. It checks all 15 files, including the backbone traffic mix.
Per-case `*-neighbors/database/routes/config.txt` and container logs support
diagnosis. Instructor files reveal intended faults and are separate from the
student capture download. Do not copy container files or private keys into the
public test-data directory.

Checks require normal traffic to be the majority, at least 200 non-OSPF frames,
HTTP/TLS/TCP/ICMP/DNS presence, no malformed packets, correct authentication
type, expected neighbor progress/failure, all five OSPF message types in working
cases, actual LSA bodies and NSSA translation at the backbone capture point.
They inspect each individual LSA's own type/ID/mask rather than conflating
different LSAs in one frame. They do not prove every MD5 digest independently,
every possible routing failure, or complete class-room suitability.

## Interrupted run and cleanup

The generator uses a project named `ospf-ci-<generator-pid>`. A normal run uses
`finally` to remove its own containers/networks, including most errors. If the
VM/process was forcibly stopped, list projects with `docker compose ls -a`,
identify **your own** project, then use its exact name and output directory:

```bash
export COMPOSE_PROJECT_NAME=ospf-ci-<your-generator-pid>
export OSPF_OUTPUT_DIR=/tmp/ospf-training-captures
docker compose -f INSTALLFILES/DOCKERFILES/OSPF-ANALYSIS/compose.yaml down --remove-orphans
```

Keep the captures/evidence needed for teaching. Do not run broad Docker prune
commands on a shared server. Image builds require Internet; the actual capture
networks stay isolated. Image/package updates can change bytes, election order
or timings; compare protocol outcomes, not byte-identical fresh captures.

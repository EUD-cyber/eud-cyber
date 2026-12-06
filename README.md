# 🛡️ CyberLab
### Automated Cybersecurity Training & Penetration Testing Platform

**CyberLab** is an open-source, Proxmox-based cybersecurity training platform designed for hands-on education in ethical hacking, network security, threat detection, and incident response.

Deploy complete, isolated cybersecurity environments where students can **attack, defend, investigate, and learn** using real-world security tools.

Instructors provision a repeatable lab foundation; students configure security tools, run scoped exercises, and investigate the resulting evidence. Automated VM deployment does not replace endpoint enrollment, sensor configuration, or detection analysis.

Built for 🔴 **Red Team**, 🔵 **Blue Team**, and 🟣 **Purple Team** training.

---

## 🚀 Key Features

- 🖥️ **Automated Deployment** – Deploy complete virtual training environments on Proxmox VE.
- 🏗️ **Multi-Lab Support** – Create up to 16 independent labs on a single Proxmox host.
- ⚡ **Flexible Resources** – Big and Mini profiles with configurable CPU, RAM, and disk allocation.
- 🌐 **CyberLab V2 Portal** – Browser access through GUACVM, with dynamic SSH/RDP/VNC connections and HTTP/HTTPS forwarding managed in Settings.
- 🐉 **Offensive Security** – Kali Linux and intentionally vulnerable targets.
- 🛡️ **Defensive Security** – Optional Wazuh 5.x and T-Pot01 infrastructure for monitoring, honeypot, and investigation exercises.
- 🎯 **MrNobody Exercises** – Local P01–P11 techniques, scenarios, scheduling, reports, and bounded Master-to-Slave remote jobs.
- 🐳 **Docker Management** – Portainer integration for managing containers and Docker Compose stacks.
- 🗺️ **Interactive Topology** – Visualize, edit, and save custom network diagrams.
- 📦 **CyberRepo Integration** – Download VM images from a local image server or the internet.
- 🔧 **Modular Architecture** – Add specialized security systems when needed.
- 🔀 **Optional SONiC Switch** – Big deployments can use a managed virtual switch with 20 data ports, fixed VM cables, and VLAN 100/200/300 instead of the normal shared OVS LAN bridges.
- 🔬 **Packet Capture** – Capture-enabled GUACVM provides port selection, software mirroring, browser Wireshark, and a shared library for uploaded and saved PCAP files.

---

## 🏗️ Architecture

CyberLab runs on **Proxmox VE**, using Open vSwitch and OPNsense to create segmented virtual networks.

Each lab has its own OPNsense firewall, LAN1/LAN2/OOBM bridges, and GUACVM access portal. Proxmox hosts the VMs; GUACVM provides browser sessions and web forwarding to their services. MrNobody can run locally or use a separate Master to coordinate the supported jobs on registered Slaves.

```mermaid
flowchart TB
    USER["Student / Instructor<br/>Web browser"]

    subgraph PVE["Proxmox VE — one lab, repeated for labs 1–16"]
        subgraph GUACVM["GUACVM — CyberLab access portal"]
            PORTAL["CyberLab V2 Portal<br/>Settings: VM Connections"]
            GUAC["Apache Guacamole<br/>SSH · RDP · VNC"]
            WEB["HTTP / HTTPS forwarding<br/>Automatic external ports + NAT"]
            TOOLS["Portainer · Topology · Documentation"]

            PORTAL --> GUAC
            PORTAL --> WEB
            PORTAL --> TOOLS
        end

        ACCESS["Lab VM services<br/>Access over the OOBM network"]

        GUAC --> ACCESS
        WEB --> ACCESS

        ACCESS --> KALI["Kali01 / Kali02"]
        ACCESS --> TARGETS["VulnSrv01 / VulnSrv02<br/>AppSrv01 / Client01"]
        ACCESS --> WAZUH["Wazuh<br/>Dashboard + SSH"]
        ACCESS --> TPOT["T-Pot01<br/>Web interface + SSH"]
        ACCESS --> MRN["MrNobody<br/>Web interface + SSH"]
        ACCESS --> FW["OPNsense<br/>Web interface + SSH"]

        FW -. "Firewall and routing" .-> LAN["Isolated lab networks<br/>LAN1 · LAN2"]
        LAN -. "Exercise traffic" .-> KALI
        LAN -. "Exercise traffic" .-> TARGETS
        LAN -. "Monitoring / exercises" .-> WAZUH
        LAN -. "Honeypot traffic" .-> TPOT
        LAN -. "Exercise traffic" .-> MRN
    end

    USER -->|"HTTPS"| PORTAL
```

Solid arrows show browser access to VM services. Dashed arrows show lab network connectivity and exercise traffic; sensor enrollment and detection integration remain exercise configuration tasks.

### 🖥️ Core Systems

Big and Mini deployments include four core systems, with additional virtual machines selected before deployment.

| Component | Purpose |
|---|---|
| **OPNsense** | Firewall, routing, and network segmentation |
| **GUACVM** | CyberLab V2 portal, Guacamole, and Portainer |
| **Kali01** | Penetration testing and ethical hacking |
| **VulnSrv01** | Vulnerable Linux training target |

### 🧩 Optional Components

| Component | Purpose |
|---|---|
| **Wazuh (WAZUH)** | Wazuh 5.0.0-rc2 all-in-one manager, indexer, and dashboard on Ubuntu 26.04 |
| **Kali02** | Additional penetration testing workstation |
| **VulnSrv02** | Additional vulnerable Linux target |
| **AppSrv01** | Docker workloads and application security exercises |
| **Client01** | Ubuntu desktop for endpoint security training |
| **T-Pot01 (TPOT01)** | Automated T-Pot honeypot installation on Ubuntu 26.04 |
| **MrNobody** | Standalone exercises or Slave/Agent connected to a separate Master |

Additional standalone tools and deployment scripts are available in the repository.

**Windows Server 2025 — OPTIONAL add-on:** integrate separately for Active Directory and Windows security exercises; it is not part of the core installer.

WAZUH currently pins a **5.x prerelease (5.0 RC2)**. Wazuh and T-Pot are selectable in Big/Mini and Single VM. See the [installation and fresh Single VM test guide](INSTALLFILES/docs/wazuh5x-ubuntu2604.md) for requirements, credentials, health checks, and live acceptance steps.

Wazuh's ML integration prepares OpenSearch Anomaly Detection and the SSH authentication-volume template. The detector is created once source data exists and is left **stopped** for the instructor to start after agent enrollment and event checks. Each reusable detector has its own English guide in [WAZUH-DETECTION](INSTALLFILES/TESTFILES/WAZUH-DETECTION/README.md). See [ML deployment and agent download handling](INSTALLFILES/docs/wazuh-ml-ztd.md) for setup and testing.

---

## 🌐 Network Infrastructure

CyberLab uses **Open vSwitch (OVS)** and OPNsense to provide network isolation, routing, and segmentation.

| Network | Subnet | Purpose |
|---|---|---|
| LAN1 | 192.168.1.0/24 | Workstations and attack systems |
| LAN2 | 192.168.2.0/24 | Server and security infrastructure |
| LAN3 (SONiC mode) | 192.168.3.0/24 | Additional segmented exercise network |
| OOBM | 172.20.0.0/24 | Out-of-band management |

Each lab receives dedicated virtual network infrastructure and lab-specific VM names. The same internal subnets are reused on separate lab bridges; external OPNsense/GUACVM access is configured during installation.

### Optional SONiC network

**Big → SONiC** provisions one SONiC VS switch per lab: 20 access ports, VLAN **100 for LAN1**, **200 for LAN2**, and **300 for LAN3**, with separate OOBM management (primary switch: `172.20.0.201/24`). OPNsense supplies routing; the switch has no data IP addresses. The switch defaults add **2 vCPU, 4 GiB RAM and a 16 GiB disk** per lab. Normal OVS remains available in Big; Mini uses Normal OVS.

Each data port has its own OVS cable, named after the SONiC interface, for example `SW_LAN1_Eth4` → `Ethernet4` in lab1. SONiC's tested Force10-S6000 profile numbers ports `Ethernet0, Ethernet4, …, Ethernet76`. The fixed plan assigns selected VMs to their original LAN and reserves slots for unselected optional VMs. Full installations set initial port descriptions from the selected roles; students can edit descriptions afterward. Seven spare cables are available for manually added VMs. Leave the Proxmox VLAN Tag empty on these access cables and configure the guest IP/gateway for the selected VLAN.

**Single VM → SONiC switch (20 ports)** creates either the primary switch or an additional switch with a chosen OOBM address. It creates cables without moving existing endpoint VMs. Later Single installations of known endpoint roles use their reserved cables when a ready primary switch is recorded. Extra switches require manual endpoint attachment and any inter-switch configuration.

The installer pins an Azure SONiC VS build and reuses a verified image cache. Serial bootstrap configures VLANs, OOBM and restricted capture control; native ZTP is unavailable in this image. VS forwarding is a software PoC and can be substantially slower than ordinary OVS. See the [complete port plan, installation and CLI guide](INSTALLFILES/SONIC/README.md) and [third-party licensing](THIRD-PARTY-NOTICES.md).

---

## 🌍 CyberLab V2 Web Portal

The integrated HTTPS portal provides a central interface for accessing and working with the laboratory environment.

- **Connections** – Live browser-based SSH, RDP, and VNC sessions through Apache Guacamole, plus HTTP/HTTPS service links.
- **Labs** – Portainer-based Docker and container management.
- **Topology** – Interactive network diagram editor with persistent storage.
- **Documentation** – Built-in configuration and usage guides.
- **Settings → VM Connections** – Add, edit, hide/show, or remove connections, including manual SSH/RDP/VNC credentials and HTTP/HTTPS destinations.
- **Packet Capture** (capture-enabled installations) – Select any of the primary switch's 20 data ports, including empty ports, view live descriptions/VLANs and VM attachments, and start or stop RX/TX/both software mirroring. Open Wireshark inside the portal or in a separate window.

All accessible through a standard web browser, without requiring separate remote desktop clients.

Fresh GUACVM starts with an empty connection database and provisions only the selected per-VM `connections.json` profiles. Guacamole IDs are allocated dynamically. Installer reconciliation preserves manual edits and removals; a connection entry describes the installation plan, not target health.

For HTTP/HTTPS, select the destination protocol, host, and actual service port. GUACVM automatically allocates an external port and applies persistent NAT, with pending/active status in Settings. Web forwarding uses TCP NAT rather than a Guacamole session; it preserves the destination protocol and certificate.

Connection administration is intentionally login-free: every visitor with portal access can change connections. Use within the controlled lab network. See [Settings and API connection management](INSTALLFILES/GUACVM/VM-CONNECTIONS.md), [HTTP/HTTPS NAT](INSTALLFILES/GUACVM/HTTP-HTTPS-NAT.md), and [installer-driven profiles](INSTALLFILES/GUACVM/INSTALL-MANIFEST.md).

Wireshark receives mirrored packets through a dedicated, unaddressed `mirror0` interface; its isolated container has no access to GUACVM's physical WAN/OOBM interfaces. There is no separate Wireshark login. Mirroring starts only when requested. This VS integration uses Linux `tc` software mirroring, rather than relying on native SPAN reporting an active session.

The file library accepts `.pcap` and `.pcapng` uploads. To open a listed file, select **Åbn i Wireshark**, then paste its displayed path into Wireshark's **File → Open**. Save live captures with **File → Save As** under `/captures/saved/`, then refresh the library. Both uploaded and saved files can be downloaded or deleted with confirmation. Files survive reboot/container recreation; back them up before deleting or reinstalling GUACVM. Uploads are limited to 100 MiB per file, 100 files and a 1 GiB library threshold; these are upload limits, not a disk quota on live captures. See [capture installation, operation and storage](INSTALLFILES/CAPTURE/README.md).

---

## ⚡ Automated Deployment

CyberLab provides a menu-driven Bash installer with dynamic hardware calculations and optional VM selection.

Run as **root on the Proxmox host**, with suitable storage, network access, and capacity for the selected systems.

```bash
git clone https://github.com/EUD-cyber/eud-cyber.git
cd eud-cyber
bash install.sh
```

### Installation Profiles

- **Big** – Full-size hardware allocation for laboratory systems.
- **Mini** – Reduced hardware allocation for smaller servers.

Both profiles use the same core systems and offer the same optional components.

Big additionally offers **Normal OVS** or **SONiC network**. SONiC and its capture infrastructure are installed before GUACVM in the background deployment worker. Normal OVS Big/Mini does not install Wireshark or show the Packet Capture tab. Single VM → GUACVM offers **Without Wireshark** (default) or **With Wireshark**, which requires the primary SONiC switch and MIRROR infrastructure to be installed first.

The installer supports **1–16 labs** and displays estimated total vCPU, RAM, and disk requirements before deployment.

**Single VM** deploys one selected component to a chosen lab, with Big/Mini resource defaults and checks for required bridges and existing VMs. MrNobody Master is a Single VM role; Big/Mini offers Standalone or Slave/Agent and prompts for the Slave's reachable Master address.

```text
CyberLab Installer
│
├── Select image source
│   ├── Internet
│   └── CyberRepo
│
├── Select storage and network
│
├── Select profile
│   ├── Big
│   ├── Mini
│   └── Single VM → component / resources / lab or role
│
├── Number of labs (1–16)
│
├── Select optional systems
│
└── Deploy CyberLab
```

Each VM receives a unique lab-based name, such as `lab1-kali01` or `lab2-opnsense`.

Deployment starts with OPNsense, followed by the remaining systems. Existing lab-name conflicts are checked before installation to protect previously deployed environments.

OPNsense WAN, GUACVM and optional MrNobody Master address prompts remain interactive. The background deployment runs in tmux; reconnect on Proxmox with `tmux attach -t deploy-all` and detach with **Ctrl+B**, then **D**. GUACVM preparation embeds one consistent local snapshot of CyberLab frontend/API assets into cloud-init, preventing mixed application versions if GitHub changes during boot. OS packages and Docker images still require downloads.

---

## 🎯 Cybersecurity Training

CyberLab supports hands-on security exercises across multiple disciplines.

- 🔴 **Red Team** – Reconnaissance, vulnerability scanning, exploitation, and web security.
- 🔵 **Blue Team** – SIEM monitoring, threat detection, alert investigation, and incident response.
- 🟣 **Purple Team** – Attack simulations, MITRE ATT&CK mapping, and detection validation.
- 🌐 **Network Security** – Firewalls, segmentation, access control, and network analysis.
- 🔐 **Application Security** – OWASP Top 10, insecure configurations, and vulnerable applications.
- 🔎 **SOC Operations** – Log analysis, threat hunting, and security investigations.

The platform enables students to experience both sides of cybersecurity: **how attacks happen and how defenders respond.**

Provisioning creates the selected VMs, network foundation, and service bootstraps. **Students still install/enroll Wazuh agents on endpoints and configure Suricata rules, logging, and Wazuh integration** as part of the exercise. A successful deployment or MrNobody Receiver receipt does not establish sensor coverage or detection.

### MrNobody: roles, scenarios, and controls

- **Standalone** runs techniques and scenarios locally without a Master connection.
- **Slave/Agent** runs exercises locally and connects outbound to its configured Master for registration, heartbeat, job polling, and report synchronization. Explicit Lab Mode automatically enrolls each Slave with its own persistent identity.
- **Master** lists Agents, shows synchronized reports and Receiver evidence, and controls the implemented remote jobs. In explicit Lab Mode, visitors can operate registered Slaves; protected installations retain separate administrator/HTTPS setup.

The local **Attack Techniques** catalogue implements P01 Discovery, P02 Web Discovery, P03 Initial Access (SSH/RDP/WinRM), P04 Internal Discovery, P05 Synthetic Data Staging, P06 Exfiltration, P07 Impact/Ransomware Simulation, P08 Wordlist Authentication, P09 AD Privilege Escalation, P10 Custom Remote Command, and P11 Persistence. P07 uses synthetic exercise files without cryptographic encryption; P09 makes actual lab AD changes and requires suitable Windows access and permissions.

**Scenarios** includes Recon Only (P01 → P02), the built-in Full Incident campaign, and a Custom Scenario Builder. Full Incident combines P01–P11 with optional P08/P10. Local controls include Dry Run, target/credential configuration, timing profiles, Scheduler, live execution status/output, Stop, and reports with Investigation/Ground Truth and HTML/PDF/JSON exports. Stop ends execution; target artifacts and AD changes require the documented cleanup or lab restore. See [scenario presets](INSTALLFILES/docs/mrnobody-scenario-presets.md) and [UI guide and screenshots](INSTALLFILES/docs/mrnobody-ui-redesign.md).

**Agents → View agent → Remote jobs** currently supports one selected Slave and one active job at a time:

| Remote operation | Implemented scope |
|---|---|
| **P01 Discovery** | One explicit private IPv4 CIDR (/24–/32), bounded execution, Stop, and synchronized phase report |
| **P02 Web Discovery / P03 Initial Access** | Existing Slave configuration forms and Dry Run, execution on the selected Slave, Stop/status, and synchronized reports; both roles require updated code and explicit Lab Mode |
| **Fixed P11 Live Lab** | Three synthetic beacons, 30 seconds apart, to Master Receiver; status and confirmed Stop request, without a normal campaign report |

Remote P04–P10, general P11 persistence actions, Full Incident/custom scenario dispatch, and multi-Agent campaigns are not implemented. Run those supported local exercises through the Slave frontend. Remote Stop remains a request until terminal job status; an Online heartbeat alone does not verify execution or cleanup.

Local Slave **P06/P11 Live Lab**, including explicit opt-ins for a manual Full Incident run, can send a generated P06 test file or bounded synthetic P11 beacons to Master Receiver. **Detection Validation** compares operator-imported Wazuh/Suricata NDJSON with verified receipts; it does not fetch SIEM alerts or deploy detection rules automatically.

Open **Help** (`/help`) on the installed frontend for separate English [Master](INSTALLFILES/TESTFILES/ATTACKER-V2/web/templates/help_master.html) and [Slave/Standalone](INSTALLFILES/TESTFILES/ATTACKER-V2/web/templates/help_slave.html) guides. See [Master/Slave installation](INSTALLFILES/docs/mrnobody-single-vm.md), [Lab Mode setup](INSTALLFILES/TESTFILES/ATTACKER-V2/docs/lab-mode-ztd.md), [P01 remote control](INSTALLFILES/docs/mrnobody-remote-discovery.md), [P02/P03 scope and acceptance](INSTALLFILES/docs/mrnobody-remote-phases-batch1.md), and [HTTPS/NAT validation](INSTALLFILES/docs/mrnobody-help-origin-validation.md). Live Proxmox deployment and target-side acceptance remain separate from the documented automated tests.

---

## 🧰 Technology Stack

`Proxmox VE` · `KVM/QEMU` · `Open vSwitch` · `OPNsense` · `Kali Linux` · `Wazuh` · `Docker` · `Portainer` · `Apache Guacamole` · `Ubuntu` · `OWASP Juice Shop` · `MrNobody` · `Python` · `Flask` · `Bash`

Optional network analysis: **SONiC VS**, **Wireshark** and the **LinuxServer.io Wireshark container**.

## Third-party software and acknowledgements

CyberLab integrates SONiC, an open-source network operating system maintained by the SONiC community. The upstream [sonic-buildimage project](https://github.com/sonic-net/sonic-buildimage) is licensed under [Apache License 2.0](https://github.com/sonic-net/sonic-buildimage/blob/master/LICENSE), which permits use in this training environment subject to its terms. The downloaded SONiC image includes additional components with their own licenses. Preserve applicable license, copyright and NOTICE files; redistribution can also require source code or source offers for included copyleft components. See [third-party notices and redistribution guidance](THIRD-PARTY-NOTICES.md). CyberLab is an independent integration and does not imply endorsement by SONiC, Microsoft, or other upstream projects.

---

## ⚠️ Disclaimer

CyberLab is intended for **authorized cybersecurity education, research, and testing only**.

The platform contains intentionally vulnerable systems and offensive security tools. All testing must be performed within controlled, isolated environments with appropriate authorization.

---

### 🛡️ CyberLab — Learn. Attack. Detect. Defend.

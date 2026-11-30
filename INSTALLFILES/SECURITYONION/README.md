# Security Onion i CyberLab

Denne mappe indeholder en selvstændig installer og `SECURITYONION_userdata.yaml`
til én Security Onion-VM i et eksisterende CyberLab. I hovedinstalleren vælges
**Single VM → Security Onion → Big/Mini → labnummer**. Big/Mini angiver VM'ens
størrelse. Security Onion er endnu ikke et tilvalg ved oprettelse af et helt lab.

## Status og forudsætning

Implementationen bruger et Security Onion-image, som klargøres én gang. Den
installerer ikke Security Onion automatisk fra ISO. Før første udrulning skal
det rigtige image bygges, kontrolleres og registreres på Proxmox-værten. Der
medfølger ingen appliance, adgangskoder eller færdig SHA256 i Git.

Security Onion understøtter ikke officielt automatisk førstegangsinstallation:
https://github.com/Security-Onion-Solutions/securityonion/discussions/15801
Den oprindelige installation fra officiel ISO følger:
https://docs.securityonion.net/en/3/main/installation/

## Klargør image én gang

1. Opret en Proxmox-VM med mindst 4 vCPU, 24 GiB RAM og **én scsi0-disk på
   mindst 200 GiB**. Brug VirtIO SCSI og tre VirtIO-netkort i denne rækkefølge:
   net0 = lab OOBM, net1 = lab LAN1, net2 = lab LAN2. Frakobl ISO-drevet efter
   installationen; backup må kun indeholde scsi0, net0/net1/net2 og ingen
   cloud-init-disk, ekstra netkort eller Proxmox hookscript.
2. Installer den officielle Security Onion ISO. Vælg **Standalone**, ens18 som
   management med **172.20.0.30/24**, gateway og DNS **172.20.0.2**. Vælg både
   **ens19 og ens20** som sniffing-interfaces, uden IPv4 og IPv6. Management har
   den eneste default-route. Tillad adgang til webkonsollen fra labbets OOBM-net
   (herunder GUACVM 172.20.0.1). Kontroller DNS og internetadgang via OPNsense.
3. Behold det hostname, som blev valgt under opsætningen. Netværksprofiler skal
   være bundet til interfacenavn/PCI-rækkefølge og kunne tåle nye MAC-adresser.
   Installationen må ikke være tilsluttet en ekstern Security Onion-grid eller
   have registreret eksterne endpoint-agenter.
4. Opret labbets ønskede administratorlogin i Security Onion. Login følger med
   imaget; CyberLab logger det ikke og indsætter ingen standardadgangskode.
5. Kopier `prepare-image.sh` og `health.py` til samme mappe inde i VM'en. Kør:

   ```bash
   sudo bash prepare-image.sh cyberlab-so-001 <installeret-version>
   ```

   Scriptet installerer QEMU Guest Agent og cloud-init, bevarer Security Onions
   hostname og netværksopsætning og kontrollerer image-kontrakten. Afprøv en ny
   MAC-adresse og fuld genstart før den endelige klargøring. Kør klargøringsscriptet
   til sidst og sluk derefter uden endnu en opstart, så cloud-init er renset til
   næste udrulning.
6. Sluk VM'en, og lav en **stoppet** backup på Proxmox:

   ```bash
   vzdump <image-vmid> --mode stop --compress zstd --dumpdir /var/lib/vz/dump
   sha256sum /var/lib/vz/dump/<backup>.vma.zst
   ```

   Backup kan distribueres via CyberRepo, men skal ligge lokalt på deployment-
   værten før udrulning. Et klargjort image indeholder sin Security Onion-identitet,
   certifikater og login. Kopierne er beregnet til separate, isolerede træningslabs;
   de må ikke sammenføjes til én grid. Lav et nyt image ved versions- eller loginændringer.

## Registrer image på Proxmox

`install.sh` viser nu **Security Onion image-kilde** i starten sammen med Ubuntu,
Kali og OPNsense. Vælg en lokal imagebeskrivelse, URL til en imagebeskrivelse
eller en beskrivelse fundet på CyberRepo. Valget vises i billedoversigten.
Hvis Security Onion ikke skal bruges, vælges **0 / Spring over**. Hvis man senere
vælger Security Onion uden en kilde, stopper menuen med en forklaring, før der
oprettes en VM. Der medfølger fortsat ikke et færdigt appliance-image.

For CyberRepo placeres backup og JSON-beskrivelse under `images/securityonion/`,
og JSON-filen tilføjes til den almindelige `manifest.json`-filliste. Brug
`image.remote.example.json` som skabelon: `backup` er en URL eller en sti relativt
til beskrivelsens URL. Udfyld image-id, version og SHA256 fra det klargjorte image.
Der er ingen foruddefineret offentlig download af et færdigt CyberLab-image;
en officiel Security Onion ISO kan ikke vælges som erstatning for dette image.

Kun den lille imagebeskrivelse hentes ved valget. Den store backup hentes først,
når Security Onion vælges som Single VM. Downloaden gemmes i
`INSTALLFILES/IMAGES/SECURITYONION`, kontrolleres med SHA256 og genbruges ved
senere installationer. Afbrudte downloads eller filer med forkert checksum bruges ikke
til at oprette VM'er. SHA256 er en integritetskontrol; vælg en kilde, du stoler på.

Den eksisterende lokale registrering kan stadig bruges:

Kopier `image.example.json` til `/etc/cyberlab/securityonion.json`. Erstat alle
pladsholdere med image-id og version fra klargøringen, absolut backupsti og den
beregnede SHA256. En alternativ manifeststi kan angives med
`SECURITYONION_CONFIG`. Manifestet evalueres aldrig som shellkode.

```bash
cd INSTALLFILES
python3 SECURITYONION/deploy.py 1 --preflight
# Eller vælg Single VM → Security Onion i hovedinstalleren.
# Gendan kun Security Onion i eksisterende lab1:
bash SECURITYONION/SECURITYONION_installer.sh 1
```

Installeren kræver, at det valgte labs OOBM/LAN1/LAN2 allerede findes. Installation
af denne VM ændrer ikke andre VM'er. En dublet afvises. En delvist gendannet VM
bevares til fejlsøgning; der foretages ingen automatisk sletning ved fejl.

| Eksempel | vCPU | RAM | Diskudvidelse oven på image |
|---|---:|---:|---:|
| Big / direkte standard | 8 | 32 GiB | +64 GiB |
| Mini i Single VM-menuen | 4 | 24 GiB | +32 GiB |

`SECURITYONION_CPU`, `SECURITYONION_MEM` (MiB) og `SECURITYONION_HDD` kan
overskrives på samme måde som de andre VM'er. `LOCAL` vælger snippet-storage og
`LVM` vælger disk-storage (standard: `local` og `local-lvm`). Begge skal være aktive
og understøtte den relevante indholdstype. HDD er **udvidelse af den virtuelle
disk**; det klargjorte images mindst 200 GiB kommer oven i denne værdi.
Udvidelse af gæstens partitioner/filsystemer
skal være håndteret af imaget, hvis den ekstra plads skal tages i brug automatisk.
Den mindre variant er stadig en fuld Standalone-installation og sænkes ikke under leverandørens
minimum: https://docs.securityonion.net/en/3/main/hardware/#minimum-specs

## Trafik og adgang

Management kører kun på OOBM **172.20.0.30**. LAN1 og LAN2 spejles hver til sit
sensorkort via OVS. Installeren ændrer kun mirrors med navne
`cyberlab-so-lab<N>-lan1` og `cyberlab-so-lab<N>-lan2`; andre mirrors bevares.
En systemd-service genskaber spejlingen, når Proxmox eller VM'en genstartes og
tap-portene oprettes igen. En mirror-destinationsport bruges kun til sniffing.

Hvis der findes en GUACVM i det valgte lab, tilføjes HTTPS/443 til 172.20.0.30 i installationsmanifestet
automatisk via QEMU Guest Agent, hvorefter portalens eksisterende
reconciler opretter forbindelsen. Eksisterende profiler og manuelt redigerede
forbindelser bevares. Dette kræver en GUACVM-version med installation-manifest
og fungerende Guest Agent; en ældre portal skal opdateres først.

Installeren renderer `SECURITYONION_userdata.yaml` til den valgte snippet-storage
og tilslutter et NoCloud-drev til den gendannede VM. Userdata registrerer
udrulningsmetadata og starter Guest Agent uden at ændre den klargjorte identitet,
login eller netværk. Det klargjorte image skal være lavet med `prepare-image.sh`.

Installeren kræver både korrekt image-id/version, afsluttet cloud-init, fungerende Guest Agent,
netværkskontrakt, `so-status -q` og svar fra den lokale HTTPS-konsol. Først derefter
oprettes mirrors og snapshot **cyberlab-ready**. Standard-opstartstimeout er 1800
sekunder, justerbar med `SECURITYONION_BOOT_TIMEOUT` (60–14400 sekunder).

## Verifikation på det rigtige lab

Offline-tests bruger stubber for Proxmox og OVS; de beviser ikke, at et image er
klart. Før integrationen kan godkendes til brug skal en rigtig Single VM-udrulning
gennemføres: log ind i konsollen, skab kendt testtrafik på både LAN1 og LAN2 og
find den i Zeek/Suricata, genstart VM og Proxmox og gentag. Kontroller, at et andet
lab ikke modtager trafikken. Tilvalg ved oprettelse af hele labs kan derefter bygges ovenpå.

Offline-tests (ingen rigtige VM'er eller tjenester startes):

```bash
python3 -m unittest discover -s INSTALLFILES/SECURITYONION/tests -v
```

Fejlsøgning på Proxmox:

```bash
systemctl status cyberlab-securityonion-lab1.service
journalctl -u cyberlab-securityonion-lab1.service
ovs-vsctl list Mirror
qm guest exec <vmid> -- /usr/local/sbin/cyberlab-securityonion-health
```

Ved bevidst afinstallation skal labbets mirror-service stoppes og de to navngivne
mirrors fjernes, før VM'en slettes. Ingen andre bridges eller mirrors må ryddes.

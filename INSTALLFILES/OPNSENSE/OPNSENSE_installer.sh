#!/bin/bash
set -euo pipefail
IFS=$'\n\t'

LAB="$1"

if [[ -z "$LAB" ]] || ! [[ "$LAB" =~ ^[0-9]+$ ]]; then
  echo "Usage: $0 <lab-number>"
  exit 1
fi

LOGFILE="$(pwd)/LOGS/OPNSENSE_lab${LAB}.log"

# Create log file and ensure permissions
touch "$LOGFILE"
chmod 600 "$LOGFILE"

# Redirect all output (stdout + stderr) to log AND console
exec > >(tee -a "$LOGFILE") 2>&1

echo "===== OPNSENSE installation started at $(date) ====="

### ===== VARIABLES =====
START_VMID=$((LAB * 1000))
BASE_NAME="lab${LAB}-opnsense"
RAM="${OPNSENSE_MEM:-4096}"
CORES="${OPNSENSE_CPU:-4}"
DISK_SIZE="${OPNSENSE_HDD:-30G}"

# Proxmox storage
DISK_STORAGE="${LVM:-local-lvm}"
ISO_STORAGE="${LOCAL:-local}"

# Bridges
WAN_BRIDGE="${BRIDGE:-vmbr0}"
LAN_BRIDGE="lab${LAB}_lan1"
LAN_BRIDGE1="lab${LAB}_lan2"
OOBM="lab${LAB}_oobm"
if [[ "${CYBERLAB_OT_ENABLED:-0}" == 1 ]]; then LAN3_BRIDGE="lab${LAB}_lan3"; fi
if [[ "${CYBERLAB_MOBILE_ENABLED:-0}" == 1 ]]; then LAN4_BRIDGE="lab${LAB}_lan4"; fi
if [[ "${CYBERLAB_NETWORK_MODE:-ovs}" == sonic ]]; then
  source "$(dirname -- "${BASH_SOURCE[0]}")/../SONIC/network.sh"
  cyberlab_sonic_network OPNSENSE
fi


#gammel image
#OPN_VERSION="${OPNSENSE_VERSION:-25.7}"
#IMG_BASE="OPNsense-${OPN_VERSION}-nano-amd64.img"
#IMG_BZ2="${IMG_BASE}.bz2"

#ny test image 

OPN_VERSION="${OPNSENSE_VERSION:-25.7}"
DEFAULT_OPNSENSE_URL="https://pkg.opnsense.org/releases/${OPN_VERSION}/OPNsense-${OPN_VERSION}-nano-amd64.img.bz2"
OPNSENSE_DOWNLOAD_URL="${OPNSENSE_IMG_URL:-$DEFAULT_OPNSENSE_URL}"
IMG_BZ2="$(basename "$OPNSENSE_DOWNLOAD_URL")"
IMG_BASE="${IMG_BZ2%.bz2}"



IMG_DIR="$(pwd)/OPNSENSE"
IMG_PATH="${IMG_DIR}/${IMG_BASE}"
IMG_BZ2_PATH="${IMG_DIR}/${IMG_BZ2}"

ISO_PATH="/var/lib/vz/template/iso/opnsense-lab${LAB}-config.iso"


CONFIG_ISO="$(pwd)/OPNSENSE/lab${LAB}/iso"
CONFIG_SRC="${CONFIG_ISO}/conf/config.xml"

if [[ ! -f "$CONFIG_SRC" ]]; then
  echo "❌ Config not found for lab $LAB:"
  echo "   $CONFIG_SRC"
  exit 1
fi

### ===== DOWNLOAD IMG.BZ2 =====
if [[ ! -f "$IMG_PATH" ]]; then
  if [[ ! -f "$IMG_BZ2_PATH" ]]; then
    echo "Downloading OPNsense nano image..."
    #wget -O "$IMG_BZ2_PATH" \
    #  https://pkg.opnsense.org/releases/${OPN_VERSION}/${IMG_BZ2}
    echo "Downloading OPNsense image from:"
    echo "  $OPNSENSE_DOWNLOAD_URL"

    wget \
      --tries=5 \
      --timeout=60 \
      --show-progress \
      -O "$IMG_BZ2_PATH" \
      "$OPNSENSE_DOWNLOAD_URL"
  fi

  echo "Unpacking image..."
  bunzip2 -fk "$IMG_BZ2_PATH"
fi


## ===== REBUILD ISO FROM THE CURRENT NETWORK PLAN =====
if [[ -f "$CONFIG_SRC" ]]; then
  echo "Generating config ISO for lab $LAB"
  cd "$CONFIG_ISO"
  genisoimage -o "$ISO_PATH" -J -r -V "OPNCONF_LAB${LAB}" .
fi


# ===== Find next free VMID =====
VMID=$START_VMID
while qm status $VMID &>/dev/null || [[ ",${SONIC_RESERVED_VMIDS:-}," == *",${VMID},"* ]]; do
    VMID=$((VMID + 1))
done
echo "Selected free VMID: $VMID"

# ===== Handle VM name collision =====
VM_NAME="$BASE_NAME"
COUNT=1
while qm list | awk '{print $2}' | grep -x "$VM_NAME" &>/dev/null; do
    VM_NAME="${BASE_NAME}-${COUNT}"
    COUNT=$((COUNT + 1))
done
echo "VM name to use: $VM_NAME"


EXTRA_NICS=()
if [[ "${CYBERLAB_NETWORK_MODE:-ovs}" == sonic || "${CYBERLAB_OT_ENABLED:-0}" == 1 ]]; then
  EXTRA_NICS=(--net4 "virtio,bridge=$LAN3_BRIDGE")
fi

if [[ "${CYBERLAB_MOBILE_ENABLED:-0}" == 1 ]]; then
  [[ "${CYBERLAB_OT_ENABLED:-0}" == 1 ]] || { echo "LAN4 requires LAN3/net4" >&2; exit 1; }
  EXTRA_NICS+=(--net5 "virtio,bridge=$LAN4_BRIDGE")
fi

### ===== CREATE VM =====
qm create $VMID \
  --name "$VM_NAME" \
  --memory $RAM \
  --cores $CORES \
  --cpu host \
  --bios seabios \
  --ostype l26 \
  --scsihw virtio-scsi-pci \
  --net0 virtio,bridge=$LAN_BRIDGE \
  --net1 virtio,bridge=$WAN_BRIDGE \
  --net2 virtio,bridge=$LAN_BRIDGE1 \
  --net3 virtio,bridge=$OOBM \
  "${EXTRA_NICS[@]}" \
  --boot order=scsi0 \
  --serial0 socket \
  --vga std

### ===== IMPORT DISK =====
qm importdisk $VMID "$IMG_PATH" $DISK_STORAGE

# Attach imported disk as scsi0
qm set $VMID --scsi0 $DISK_STORAGE:vm-$VMID-disk-0

qm disk resize $VMID scsi0 +$DISK_SIZE


# Attach cdrom to vm
qm set $VMID --ide2 local:iso/opnsense-lab${LAB}-config.iso,media=cdrom

#Creating first snapshot of the VM 
qm snapshot $VMID First_snapshot --description "Clean baseline snapshot for lab reset"

### ===== START VM =====
qm start $VMID

echo "Waiting for OPNsense bootstrap prompt..."

expect <<EOF
set timeout -1

# Attach to VM console
spawn qm terminal $VMID

# WAIT for text, then press ENTER
expect {
    "Press any key to start" {
        send "\r"
        exp_continue
    }

    "Select device to import from (e.g. ada0) or leave blank to exit" {
        send "\cd0\r"
        exit
    }
   eof
}
EOF

echo "✔ OPNsense VM $VMID deployed"

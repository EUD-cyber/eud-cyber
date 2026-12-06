#!/bin/bash
set -euo pipefail
IFS=$'\n\t'

LAB="${1:-}"
STATE_FILE="$(pwd)/GUACVM/STATE/lab${LAB}.env"

if [[ -z "$LAB" ]] || ! [[ "$LAB" =~ ^([1-9]|1[0-6])$ ]]; then
  echo "Usage: $0 <lab-number>"
  exit 1
fi

if [[ ! -f "$STATE_FILE" ]]; then
  echo "❌ Missing Guacamole network config for lab $LAB"
  echo "   Expected: $STATE_FILE"
  exit 1
fi

# Load stored IP/DNS
source "$STATE_FILE"

LOGFILE="$(pwd)/LOGS/GUACVM${LAB}.log"

# Create log file and ensure permissions
touch "$LOGFILE"
chmod 600 "$LOGFILE"

# Redirect all output (stdout + stderr) to log AND console
exec > >(tee -a "$LOGFILE") 2>&1

echo "===== GUACVM installation started at $(date) ====="

# ===== CONFIG =====
START_VMID=$((LAB * 1000))
BASE_NAME="lab${LAB}-guacvm"
IMG_URL="${LINUX_IMG:-https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.img}"
IMG_NAME="noble-server-cloudimg-amd64.img"
IMG_PATH="$(pwd)/$IMG_NAME"
ISO_STORAGE="${LOCAL:-local}"
DISK_STORAGE="${LVM:-local-lvm}"
MEMORY="${GUACVM_MEM:-4096}"       # in MB
CORES="${GUACVM_CPU:-4}"
DISK_SIZE="${GUACVM_HDD:-32G}"    # the number is in GB
BRIDGE="${BRIDGE:-vmbr0}"
BRIDGE1="lab${LAB}_oobm"
OOBM_IP="ip=172.20.0.1/24"
SNIPPET_DIR="/var/lib/vz/snippets"
SRC_USERDATA="$(pwd)/GUACVM/GUACVM_userdata.yaml"    
DST_USERDATA="GUACVM_userdata_lab${LAB}.yaml"        

DST_PATH="${SNIPPET_DIR}/${DST_USERDATA}"

echo "Checking Cloud-Init user-data snippet..."

# A new VM must not reuse a pre-manifest snippet. Preserve its first backup and
# render the exact current selection. The renderer refuses an existing GUACVM.
python3 "$(pwd)/GUACVM/prepare_install.py" --lab "$LAB" \
  --source "$SRC_USERDATA" --output "$DST_PATH"
echo "Lab-specific cloud-init manifest rendered."

# ===== Find next free VMID =====
VMID=$START_VMID
while qm status $VMID &>/dev/null; do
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

# ===== Download IMG if missing =====
if [ ! -f "$IMG_PATH" ]; then
    echo "Downloading $IMG_NAME IMG..."
    wget --show-progress -O "$IMG_PATH" "$IMG_URL"
else
    echo "IMG already exists: $IMG_PATH"
fi

# ===== Create VM =====
echo "Creating VM $VMID..."
qm create $VMID \
  --name "$VM_NAME" \
  --memory $MEMORY \
  --cores $CORES \
  --cpu host \
  --net0 virtio,bridge=$BRIDGE \
  --net1 virtio,bridge=$BRIDGE1 \
  --ostype l26

# ===== Add LVM disk =====
qm importdisk $VMID $IMG_NAME $DISK_STORAGE
qm set $VMID \
  --scsihw virtio-scsi-pci \
  --scsi0 ${DISK_STORAGE}:"vm-$VMID-disk-0"

#extend disk
qm disk resize $VMID scsi0 +$DISK_SIZE

# ===== Boot order and console =====
qm set $VMID \
  --ide2 $DISK_STORAGE:cloudinit \
  --boot c \
  --bootdisk scsi0 

# ===== Enable QEMU Guest Agent =====
qm set $VMID --agent enabled=1

# ===== Set autostart =====
qm set $VMID --onboot 1

# ===== Cloud-init =====
qm set $VMID --ipconfig0 "$GUAC_IP_ADDR" \
  --ipconfig1 $OOBM_IP \
  --searchdomain cloud.local \
  --ciupgrade 1 \
  --cicustom "user=$ISO_STORAGE:snippets/${DST_USERDATA}"


if [[ "$GUAC_IP_ADDR" != "ip=dhcp" && -n "$GUAC_DNS_SERVER" ]]; then
  qm set $VMID --nameserver "$GUAC_DNS_SERVER"
else
  echo "DHCP enabled or no DNS specified"
fi

# ===== Start VM =====
# Only install capture for the explicitly selected SONiC network profile.
# Old switch state must never activate this in an ordinary OVS installation.
if [[ "${CYBERLAB_NETWORK_MODE:-ovs}" == sonic ]]; then
  python3 "$(pwd)/CAPTURE/host.py" prepare-guac --lab "$LAB" --vmid "$VMID"
  python3 "$(pwd)/CAPTURE/host.py" render-guac --lab "$LAB" --snippet "$DST_PATH"
fi
echo "Starting VM $VMID ($VM_NAME)..."
qm start $VMID

echo "VM $VMID ($VM_NAME) started successfully!"

echo "Waiting for VM to power off..."

BOOT_TIMEOUT="${GUACVM_BOOT_TIMEOUT:-7200}"
[[ "$BOOT_TIMEOUT" =~ ^[1-9][0-9]*$ ]] || { echo "Invalid GUACVM_BOOT_TIMEOUT"; exit 1; }
BOOT_DEADLINE=$((SECONDS + BOOT_TIMEOUT))
while true; do
  STATUS=$(qm status "$VMID" | awk '{print $2}')

  if [[ "$STATUS" == "stopped" ]]; then
    echo "VM is powered off."
    break
  fi

  if (( SECONDS >= BOOT_DEADLINE )); then
    echo "GuacVM first-boot installation did not finish. VM retained; inspect /var/log/cloud-init-output.log."
    exit 1
  fi

  sleep 5
done

echo "Creating snapshot..."
qm snapshot "$VMID" First_snapshot --description "Clean baseline snapshot for lab reset"

echo "Snapshot created successfully."

echo "Starting VM again..."
qm start "$VMID"


echo "VM started."

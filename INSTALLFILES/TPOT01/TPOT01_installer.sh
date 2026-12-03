#!/bin/bash
set -euo pipefail
IFS=$'\n\t'

LAB="$1"

if [[ -z "$LAB" ]] || ! [[ "$LAB" =~ ^[0-9]+$ ]]; then
  echo "Usage: $0 <lab-number>"
  exit 1
fi

mkdir -p LOGS
LOGFILE="$(pwd)/LOGS/TPOT01_lab${LAB}.log"

# Create log file and ensure permissions
touch "$LOGFILE"
chmod 600 "$LOGFILE"

# Redirect all output (stdout + stderr) to log AND console
exec > >(tee -a "$LOGFILE") 2>&1

echo "===== TPOT01 installation started at $(date) ====="

# ===== CONFIG =====
START_VMID=$((LAB * 1000))
BASE_NAME="lab${LAB}-TPOT01"
# Dedicated Ubuntu 26.04 image; never inherit the other VMs' LINUX_IMG (24.04).
ISO_STORAGE="${LOCAL:-local}"
DISK_STORAGE="${LVM:-local-lvm}"
MEMORY="${TPOT01_MEM:-16384}"      # in MB
CORES="${TPOT01_CPU:-4}"
DISK_SIZE="${TPOT01_HDD:-60G}"    # the number is in GB
BRIDGE="lab${LAB}_lan1"
BRIDGE1="lab${LAB}_oobm"
if [[ "${CYBERLAB_NETWORK_MODE:-ovs}" == sonic ]]; then
  source "$(dirname -- "${BASH_SOURCE[0]}")/../SONIC/network.sh"
  cyberlab_sonic_network TPOT
fi
IP_ADDR="ip=192.168.1.210/24"
DNS_SERVER="192.168.1.1"
IP_GW="gw=192.168.1.1"
OOBM_IP="ip=172.20.0.210/24"
SRC_USERDATA="$(pwd)/TPOT01/TPOT01_userdata.yaml"     # source file
DST_USERDATA="TPOT01_userdata_lab${LAB}_$(date -u +%Y%m%dT%H%M%SZ).yaml"

DST_PATH="$(pvesm path "${ISO_STORAGE}:snippets/${DST_USERDATA}")"
mkdir -p "$(dirname -- "$DST_PATH")"

echo "Checking Cloud-Init user-data snippet..."

# Check if snippet already exists
if [[ -f "$DST_PATH" ]]; then
  echo "User-data already exists: $DST_PATH"
else
  echo "User-data not found. Copying..."
  cp "$SRC_USERDATA" "$DST_PATH"
  chmod 644 "$DST_PATH"
  echo "User-data copied to $DST_PATH"
fi
echo "Done."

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

# ===== Download and verify Ubuntu 26.04 cloud image =====
source "$(pwd)/ubuntu2604-image.sh"
fetch_ubuntu2604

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
qm importdisk "$VMID" "$IMG_PATH" "$DISK_STORAGE"
VOLUME="$(qm config "$VMID" | sed -n 's/^unused0: //p')"
[[ -n "$VOLUME" ]]
qm set $VMID \
  --scsihw virtio-scsi-pci \
  --scsi0 "$VOLUME"

qm disk resize $VMID scsi0 +$DISK_SIZE

# ===== Boot order and console =====
qm set $VMID \
  --ide2 $DISK_STORAGE:cloudinit \
  --boot c \
  --bootdisk scsi0 \

# ===== Enable QEMU Guest Agent =====
qm set $VMID --agent enabled=1

# ===== Set autostart =====
qm set $VMID --onboot 1

# ===== Cloud-init =====
qm set $VMID --ipconfig0 $IP_ADDR,$IP_GW \
  --ipconfig1 $OOBM_IP \
  --searchdomain cloud.local \
  --nameserver $DNS_SERVER \
  --ciupgrade \
  --cicustom "user=$ISO_STORAGE:snippets/${DST_USERDATA}"

# ===== Start VM =====
echo "Starting VM $VMID ($VM_NAME)..."
qm start $VMID

echo "VM $VMID ($VM_NAME) started successfully!"

echo "Waiting for VM to power off..."

deadline=$((SECONDS + ${TPOT01_BOOT_TIMEOUT:-7200}))
while (( SECONDS < deadline )); do
  STATUS=$(qm status "$VMID" | awk '{print $2}')

  if [[ "$STATUS" == "stopped" ]]; then
    echo "VM is powered off."
    break
  fi

  sleep 5
done
[[ "$(qm status "$VMID" | awk '{print $2}')" == stopped ]] || {
  echo "T-Pot timed out; inspect cloud-init in VM $VMID. No snapshot created." >&2; exit 1;
}

echo "Creating snapshot..."
qm snapshot "$VMID" First_snapshot --description "Clean baseline snapshot for lab reset"

echo "Snapshot created successfully."

echo "Starting VM again..."
qm start "$VMID"

echo "VM started."

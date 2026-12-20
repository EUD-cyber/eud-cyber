#!/bin/bash
set -euo pipefail
IFS=$'\n\t'

LAB="$1"

if [[ -z "$LAB" ]] || ! [[ "$LAB" =~ ^[0-9]+$ ]]; then
  echo "Usage: $0 <lab-number>"
  exit 1
fi

LOGFILE="$(pwd)/LOGS/mrnobody${LAB}.log"

# Create log file and ensure permissions
touch "$LOGFILE"
chmod 600 "$LOGFILE"

# Redirect all output (stdout + stderr) to log AND console
exec > >(tee -a "$LOGFILE") 2>&1

echo "===== mynobody installation started at $(date) ====="

# ===== CONFIG =====
START_VMID=$((LAB * 1000))
BASE_NAME="lab${LAB}-MrNobody"
IMG_URL="${LINUX_IMG:-https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.img}"
IMG_NAME="noble-server-cloudimg-amd64.img"
IMG_PATH="$(pwd)/$IMG_NAME"
ISO_STORAGE="${LOCAL:-local}"
DISK_STORAGE="${LVM:-local-lvm}"
MEMORY="${MRNOBODY_MEM:-4096}"       # in MB
CORES="${MRNOBODY_CPU:-4}"
DISK_SIZE="${MRNOBODY_HDD:-32G}"    # the number is in GB
BRIDGE="lab${LAB}_lan1"
BRIDGE2="lab${LAB}_lan2"
BRIDGE1="lab${LAB}_oobm"
LAN3_BRIDGE=""
if [[ "${CYBERLAB_NETWORK_MODE:-ovs}" == sonic ]]; then
  source "$(dirname -- "${BASH_SOURCE[0]}")/../SONIC/network.sh"
  cyberlab_sonic_network MRNOBODY
elif ovs-vsctl br-exists "lab${LAB}_lan3"; then
  LAN3_BRIDGE="lab${LAB}_lan3"
fi

lan3_nic=()
lan3_cloud_init=()
if [[ -n "$LAN3_BRIDGE" ]]; then
  lan3_nic=(--net3 "virtio,bridge=${LAN3_BRIDGE}")
  lan3_cloud_init=(--ipconfig3 "ip=192.168.3.254/24")
  echo "LAN3: 192.168.3.254/24 via ${LAN3_BRIDGE}."
else
  echo "No LAN3 bridge in lab${LAB}; keeping LAN1, LAN2 and OOBM."
fi
IP_ADDR="ip=192.168.1.254/24"
IP_ADDR2="ip=192.168.2.254/24"
DNS_SERVER="192.168.1.1"
IP_GW="gw=192.168.1.1"
OOBM_IP="ip=172.20.0.254/24"
SNIPPET_PATH=$(pvesm path "${ISO_STORAGE}:snippets/mrnobody_userdata.yaml")
if [[ "$SNIPPET_PATH" != /* ]]; then
  echo "Could not resolve snippet storage ${ISO_STORAGE}." >&2
  exit 1
fi
SNIPPET_DIR=${SNIPPET_PATH%/*}
SRC_USERDATA="$(pwd)/MRNOBODY/mrnobody_userdata.yaml"     # source file
# Create a fresh private snippet so a previously generated snippet cannot supply stale settings.
mkdir -p -- "$SNIPPET_DIR"
DST_PATH=$(mktemp "${SNIPPET_DIR}/mrnobody_userdata_lab${LAB}_XXXXXX.yaml")
DST_USERDATA=${DST_PATH##*/}
cp "$SRC_USERDATA" "$DST_PATH"
chmod 644 "$DST_PATH"
echo "User-data copied to $DST_PATH"

# ===== Find next free VMID =====
VMID=$START_VMID
while (( VMID < (LAB + 1) * 1000 )) && qm status "$VMID" &>/dev/null; do
    VMID=$((VMID + 1))
done
if (( VMID >= (LAB + 1) * 1000 )); then
  echo "No free VMID in lab ${LAB}." >&2
  exit 1
fi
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
  --net2 virtio,bridge=$BRIDGE2 \
  "${lan3_nic[@]}" \
  --ostype l26

# ===== Add LVM disk =====
qm importdisk $VMID $IMG_NAME $DISK_STORAGE
qm set $VMID \
  --scsihw virtio-scsi-pci \
  --scsi0 ${DISK_STORAGE}:"vm-$VMID-disk-0"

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
  --ipconfig2 $IP_ADDR2 \
  "${lan3_cloud_init[@]}" \
  --searchdomain cloud.local \
  --nameserver $DNS_SERVER \
  --ciupgrade \
  --cicustom "user=$ISO_STORAGE:snippets/${DST_USERDATA}"

# ===== Start VM =====
echo "Starting VM $VMID ($VM_NAME)..."
qm start $VMID

echo "VM $VMID ($VM_NAME) started successfully!"

echo "Waiting for VM to power off..."

STATUS=""
deadline=$((SECONDS + 1800))
while (( SECONDS < deadline )); do
  STATUS=$(qm status "$VMID" | awk '{print $2}')

  if [[ "$STATUS" == "stopped" ]]; then
    echo "VM is powered off."
    break
  fi

  sleep 5
done
if [[ "$STATUS" != stopped ]]; then
  echo "MrNobody first boot did not power off within 30 minutes. VM $VMID retained for inspection." >&2
  exit 1
fi

echo "Creating snapshot..."
qm snapshot "$VMID" First_snapshot --description "Clean baseline snapshot for lab reset"

echo "Snapshot created successfully."

echo "Starting VM again..."
qm start "$VMID"

echo "VM started."

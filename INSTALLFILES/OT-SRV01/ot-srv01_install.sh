#!/usr/bin/env bash
set -Eeuo pipefail
IFS=$'\n\t'
LAB="${1:-}"
[[ "$LAB" =~ ^([1-9]|1[0-6])$ ]] || { echo 'Usage: ot-srv01_install.sh <lab 1-16>' >&2; exit 1; }
[[ "$EUID" -eq 0 ]] || { echo 'Run as root on Proxmox.' >&2; exit 1; }
START_VMID=$((LAB * 1000))
BASE_NAME="lab${LAB}-OT-SRV01"
MEMORY="${OTSRV01_MEM:-4096}"
CORES="${OTSRV01_CPU:-2}"
DISK_SIZE="${OTSRV01_HDD:-32G}"
BRIDGE="lab${LAB}_lan3"
BRIDGE1="lab${LAB}_oobm"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/.."
if [[ "${CYBERLAB_NETWORK_MODE:-ovs}" == sonic ]]; then
  source "$SCRIPT_DIR/../SONIC/network.sh"
  cyberlab_sonic_network OTSRV01
fi
ISO_STORAGE="${LOCAL:-local}"
DISK_STORAGE="${LVM:-local-lvm}"
[[ "$CORES" =~ ^[1-9][0-9]*$ && "$MEMORY" =~ ^[1-9][0-9]*$ && "$DISK_SIZE" =~ ^[1-9][0-9]*[GMT]$ ]] || exit 1
umask 077
mkdir -p LOGS
exec 7>"LOGS/OT-SRV01_lab${LAB}.lock"
flock -n 7 || { echo 'OT-SRV01 installation is already running.' >&2; exit 1; }
LOGFILE="$(mktemp "LOGS/OT-SRV01_lab${LAB}_XXXXXX.log")"
exec > >(tee -a "$LOGFILE") 2>&1
VMID=''
trap 'rc=$?; echo "OT-SRV01 failed at line $LINENO (exit $rc); VMID=${VMID:-not-created}. See $LOGFILE. Created VMs are retained." >&2; exit "$rc"' ERR
VMID="$(pvesh get /cluster/resources --type vm --output-format json | python3 -c '
import json, os, sys
guests=json.load(sys.stdin)
if not isinstance(guests,list) or any(not isinstance(g,dict) for g in guests): sys.exit("Invalid cluster inventory")
name=sys.argv[1].lower()
if any(str(g.get("name","")).lower()==name or str(g.get("name","")).lower().startswith(name+"-") for g in guests):
    sys.exit("OT-SRV01 already exists in this lab; no VM created")
used={int(g["vmid"]) for g in guests if "vmid" in g}
used.update(int(v) for v in os.environ.get("SONIC_RESERVED_VMIDS", "").split(",") if v)
start=int(sys.argv[2])
candidate=next((v for v in range(start,start+901) if v not in used),None)
if candidate is None: sys.exit("No free endpoint VMID in this lab")
print(candidate)
' "$BASE_NAME" "$START_VMID")"
ip link show "$BRIDGE1" >/dev/null
if [[ "${CYBERLAB_NETWORK_MODE:-ovs}" != sonic ]]; then
  python3 "$SCRIPT_DIR/lan3.py" --lab "$LAB" --apply
  echo 'LAN3/OT uses 192.168.3.1 as gateway. Existing OPNsense is not reconfigured by Single VM.'
fi
ip link show "$BRIDGE" >/dev/null
DST_USERDATA="OT-SRV01_userdata_lab${LAB}.yaml"
DST_PATH="$(pvesm path "${ISO_STORAGE}:snippets/$DST_USERDATA")"
python3 "$SCRIPT_DIR/prepare_userdata.py" "$DST_PATH"
# Share the Ubuntu 24.04 image selection/cache with the existing Ubuntu servers.
IMG_PATH="$(pwd)/noble-server-cloudimg-amd64.img"
(
  flock -w 1800 8
  if [[ ! -s "$IMG_PATH" ]]; then
    temporary="$(mktemp "${IMG_PATH}.XXXXXX")"
    trap 'rm -f -- "$temporary"' EXIT
    curl --fail --location --retry 5 --connect-timeout 30 \
      --output "$temporary" "${LINUX_IMG:-https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.img}"
    qemu-img info "$temporary" >/dev/null
    mv -- "$temporary" "$IMG_PATH"
  fi
  qemu-img info "$IMG_PATH" >/dev/null
) 8>"${IMG_PATH}.ot.lock"
qm create "$VMID" --name "$BASE_NAME" --memory "$MEMORY" --cores "$CORES" --cpu host \
  --net0 "virtio,bridge=$BRIDGE" --net1 "virtio,bridge=$BRIDGE1" --ostype l26
qm importdisk "$VMID" "$IMG_PATH" "$DISK_STORAGE"
VOLUME="$(qm config "$VMID" | sed -n 's/^unused0: //p')"
[[ -n "$VOLUME" ]]
qm set "$VMID" --scsihw virtio-scsi-pci --scsi0 "$VOLUME" --ide2 "$DISK_STORAGE:cloudinit" \
  --boot order=scsi0 --agent enabled=1 --onboot 1 \
  --ipconfig0 ip=192.168.3.20/24,gw=192.168.3.1 --ipconfig1 ip=172.20.0.30/24 \
  --nameserver 192.168.3.1 --searchdomain cloud.local --ciupgrade 0 \
  --cicustom "user=$ISO_STORAGE:snippets/$DST_USERDATA"
qm disk resize "$VMID" scsi0 "+$DISK_SIZE"
qm start "$VMID"
deadline=$((SECONDS + ${OTSRV01_BOOT_TIMEOUT:-3600}))
while (( SECONDS < deadline )); do
  if [[ "$(qm status "$VMID" | awk '{print $2}')" == stopped ]]; then
    qm start "$VMID"
  fi
  if qm guest exec "$VMID" -- /usr/bin/test -f /var/lib/cyberlab-ot/bootstrap.failed 2>/dev/null | grep -qE '"exitcode"[[:space:]]*:[[:space:]]*0'; then
    echo 'OT bootstrap failed; inspect /var/log/cloud-init-output.log in the VM.' >&2; exit 1
  fi
  if qm guest exec "$VMID" -- /bin/bash -c 'test -f /var/lib/cyberlab-ot/bootstrap.ready && cloud-init status --format json | python3 -c '\''import json,sys; sys.exit(json.load(sys.stdin).get("status") != "done")'\'' && systemctl is-active --quiet docker ssh qemu-guest-agent && docker compose version >/dev/null' 2>/dev/null | grep -qE '"exitcode"[[:space:]]*:[[:space:]]*0'; then
    qm shutdown "$VMID" --timeout 120
    [[ "$(qm status "$VMID" | awk '{print $2}')" == stopped ]]
    qm snapshot "$VMID" First_snapshot --description 'OT-SRV01 Ubuntu Docker foundation; no exercises running'
    qm start "$VMID"
    echo "OT-SRV01 ready: VM $VMID; ubuntu@172.20.0.30; LAN3/OT 192.168.3.20."
    if ! python3 "$SCRIPT_DIR/register_connection.py" "$LAB"; then
      echo 'VM is ready, but GuacVM registration is pending. Retry register_connection.py <lab>, or add SSH in Settings.' >&2
    fi
    exit 0
  fi
  echo "Waiting for OT-SRV01 cloud-init/health; remaining $((deadline - SECONDS)) seconds..."
  sleep 15
done
echo 'OT-SRV01 bootstrap timed out; VM retained, no baseline snapshot created.' >&2
exit 1

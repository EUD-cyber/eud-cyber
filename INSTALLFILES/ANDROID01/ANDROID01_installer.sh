#!/usr/bin/env bash
set -euo pipefail
LAB="$1"
BASE_NAME="lab${LAB}-android01"
MEMORY="${ANDROID01_MEM:-4096}"
CORES="${ANDROID01_CPU:-2}"
DISK_SIZE="${ANDROID01_HDD:-32G}"
BRIDGE="lab${LAB}_lan4"
OOBM_BRIDGE="lab${LAB}_oobm"
export ANDROID01_MEM="$MEMORY" ANDROID01_CPU="$CORES" ANDROID01_HDD="$DISK_SIZE"
if [[ "${CYBERLAB_NETWORK_MODE:-ovs}" == sonic ]]; then
  source "$(dirname -- "${BASH_SOURCE[0]}")/../SONIC/network.sh"
  cyberlab_sonic_network ANDROID01
fi
export ANDROID01_BRIDGE="$BRIDGE"
exec python3 "$(dirname -- "${BASH_SOURCE[0]}")/install.py" --lab "$LAB"

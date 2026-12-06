#!/usr/bin/env bash
set -euo pipefail
LAB="${1:-1}"
CORES="${SONIC_CPU:-2}"
MEMORY="${SONIC_MEM:-4096}"
DISK_SIZE="${SONIC_HDD:-16G}"
BASE_NAME="lab${LAB}-sonicsw01"
# LAN1 management/Guacamole destination: 172.20.0.201 (configured by guest_config.py).
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$SCRIPT_DIR/install.py" --lab "$LAB" --lan "${2:-1}" --cores "$CORES" --memory "$MEMORY" --disk "$DISK_SIZE" --components "${3:-}"

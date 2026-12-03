#!/usr/bin/env bash
set -euo pipefail
LAB="${1:-1}"
CORES="${SONIC_CPU:-2}"
MEMORY="${SONIC_MEM:-4096}"
DISK_SIZE="${SONIC_HDD:-16G}"
BASE_NAME="lab${LAB}-sonicsw02"
# OOBM / Guacamole SSH: 172.20.0.202. Data NICs are connected manually.
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
exec bash "$SCRIPT_DIR/../SONIC/SONIC_installer.sh" "$LAB" 2

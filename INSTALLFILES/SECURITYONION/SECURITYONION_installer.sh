#!/usr/bin/env bash
set -Eeuo pipefail
LAB="${1:-}"
[[ "$LAB" =~ ^([1-9]|1[0-6])$ ]] || { echo 'Usage: SECURITYONION_installer.sh <lab 1-16>' >&2; exit 1; }
BASE_NAME="lab${LAB}-SECURITYONION"
MEMORY="${SECURITYONION_MEM:-32768}"
CORES="${SECURITYONION_CPU:-8}"
# Additional capacity above the prepared image, matching CyberLab disk semantics.
DISK_SIZE="${SECURITYONION_HDD:-64G}"
BRIDGE="lab${LAB}_oobm"
BRIDGE1="lab${LAB}_lan1"
BRIDGE2="lab${LAB}_lan2"
# Prepared-image contract: management stays 172.20.0.30/24 on OOBM;
# deploy.py verifies it in the guest rather than rewriting Security Onion networking.
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
export SECURITYONION_MEM="$MEMORY" SECURITYONION_CPU="$CORES" SECURITYONION_HDD="$DISK_SIZE"
mkdir -p "$SCRIPT_DIR/../LOGS"
umask 077
exec > >(tee -a "$SCRIPT_DIR/../LOGS/SECURITYONION_lab${LAB}.log") 2>&1
exec python3 "$SCRIPT_DIR/deploy.py" "$LAB"

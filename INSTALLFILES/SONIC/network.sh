#!/usr/bin/env bash
# Fixed Big endpoint overrides. No endpoint move is performed by Single VM.
cyberlab_sonic_network() {
    local sonic_role="$1" sonic_root sonic_values sonic_key sonic_value
    [[ "${CYBERLAB_NETWORK_MODE:-ovs}" == sonic ]] || return 0
    sonic_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
    sonic_values="$(python3 "$sonic_root/big_network.py" bridges "$LAB" "$sonic_role")" || return 1
    while IFS='=' read -r sonic_key sonic_value; do
        case "$sonic_key" in
            BRIDGE|BRIDGE2|LAN_BRIDGE|LAN_BRIDGE1|LAN3_BRIDGE) printf -v "$sonic_key" '%s' "$sonic_value" ;;
            *) echo "Invalid SONiC network variable" >&2; return 1 ;;
        esac
    done <<< "$sonic_values"
}

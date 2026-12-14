#!/usr/bin/env bash
set -Eeuo pipefail
IFS=$'\n\t'

# CyberLab deployment phase; the caller owns profile/component selection.
# Usage: bash deploy.sh Big|Mini [lab-count] [component ...]
# Examples:
#   bash deploy.sh Big 1
#   bash deploy.sh Big 2 WAZUH MRNOBODY
#   bash deploy.sh Mini 2 WAZUH MRNOBODY
# Image/storage/network and VM_CPU/VM_MEM/VM_HDD settings come from install.sh.
# Example override: APPSRV01_CPU=2 APPSRV01_MEM=2048 APPSRV01_HDD=32G
# Direct Mini calls must supply their hardware overrides; profile defaults live
# in install.sh. Unset overrides use the shared VM installers\' original defaults.
# This file does not replace or modify install.sh or the individual VM scripts.

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd -- "$SCRIPT_DIR"

die() { printf '[ERROR] %s\n' "$*" >&2; exit 1; }
log() { printf '[+] %s\n' "$*"; }
require_command() { command -v "$1" >/dev/null 2>&1 || die "Required command not found: $1"; }

prepare_host() (
    # Preserve the former standalone setup script's shell options and scope.
    set +E +u
    set +o pipefail
    trap - ERR
    set -e
    #check if snippets folder exits if not create it
    STORAGE_CFG="/etc/pve/storage.cfg"
    STORAGE_NAME="local"
    STORAGE_PATH="/var/lib/vz"
    SNIPPETS_DIR="${STORAGE_PATH}/snippets"

    echo "Checking Proxmox snippets configuration..."

    # 1. Check storage exists
    if ! grep -q "^dir: ${STORAGE_NAME}" "$STORAGE_CFG"; then
      echo "ERROR: Storage '${STORAGE_NAME}' not found in storage.cfg"
      exit 1
    fi

    # 2. Check if snippets is already enabled
    if grep -A5 "^dir: ${STORAGE_NAME}" "$STORAGE_CFG" | grep -q "snippets"; then
      echo "✔ Snippets already enabled in storage.cfg"
    else
      echo "➕ Enabling snippets in storage.cfg..."

      # Append snippets to content line safely
      sed -i "/^dir: ${STORAGE_NAME}/,/^$/{
        s/content \(.*\)/content \1,snippets/
      }" "$STORAGE_CFG"

      echo "✔ Snippets enabled"
    fi

    # 3. Ensure snippets directory exists
    if [ ! -d "$SNIPPETS_DIR" ]; then
      echo "➕ Creating snippets directory: $SNIPPETS_DIR"
      mkdir -p "$SNIPPETS_DIR"
    else
      echo "✔ Snippets directory already exists"
    fi

    # 4. Permissions
    chmod 755 "$SNIPPETS_DIR"

    echo "✔ Proxmox snippets setup complete"

    #check if packages is installed is not install them
    PACKAGES=(wget bzip2 openvswitch-switch ifupdown2 ipcalc libguestfs-tools xz-utils unzip zip expect xorriso genisoimage rsync ansible-core tmux)

    for pkg in "${PACKAGES[@]}"; do
      if ! dpkg -s "$pkg" >/dev/null 2>&1; then
        echo "[+] Installing $pkg..."
        apt-get update -qq
        apt-get install -y "$pkg"
      else
        echo "[✓] $pkg already installed"
      fi
    done
)

if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
    printf 'Usage: bash deploy.sh Big|Mini [1-16] [component ...]\n'
    printf 'Optional components: VULNSRV02 KALI02 APPSRV01 CLIENT01 WAZUH TPOT MRNOBODY OTSRV01\n'
    printf 'Example: bash deploy.sh Big 2 WAZUH MRNOBODY\n'
    exit 0
fi

SPEC="${1:-${SPEC:-}}"
LABCOUNT="${2:-${LABCOUNT:-1}}"
case "$SPEC" in
    Big|Mini) ;;
    *) die "Profile must be Big or Mini. See: bash deploy.sh --help" ;;
esac
[[ "$LABCOUNT" =~ ^([1-9]|1[0-6])$ ]] || die "Lab count must be between 1 and 16."
export SPEC LABCOUNT
export CYBERLAB_NETWORK_MODE="${CYBERLAB_NETWORK_MODE:-ovs}"
case "$CYBERLAB_NETWORK_MODE" in
    ovs) ;;
    sonic) [[ "$SPEC" == Big ]] || die "SONiC network requires Big." ;;
    *) die "Unknown network mode." ;;
esac
export SONIC_RESERVED_VMIDS=""
export SONIC_NEW_SWITCH="" SONIC_MANAGEMENT_IP=""

# Direct calls retain the historical agent default; the menu passes its choice.
export MRNOBODY_ROLE="${MRNOBODY_ROLE:-agent}"
# Pass an explicit empty value too, overriding stale tmux server settings.
export MRNOBODY_MASTER_URL="${MRNOBODY_MASTER_URL:-}"

OPNSENSE="OPNSENSE/OPNSENSE_installer.sh"
GUAC_CONFIG="GUACVM/GUACVM_ip.sh"
# Both profiles have the same base VMs and optional components.
# Profile-specific hardware values are supplied by install.sh.
VM_SCRIPTS=("GUACVM/GUACVM_installer.sh"
            "KALI01/KALI01_installer.sh"
            "VULNSRV01/VULNSRV01_installer.sh")
declare -A selected=()
for component in "${@:3}"; do
    # Accept individual quoted tags returned by whiptail as well.
    component="${component//\"/}"
    [[ -n "$component" ]] || die "Empty optional component."
    [[ -z "${selected[$component]:-}" ]] || continue
    case "$component" in
        VULNSRV02|KALI02|APPSRV01|CLIENT01|WAZUH)
            VM_SCRIPTS+=("${component}/${component}_installer.sh") ;;
        TPOT) VM_SCRIPTS+=("TPOT01/TPOT01_installer.sh") ;;
        MRNOBODY) VM_SCRIPTS+=("MRNOBODY/mrnobody_installer.sh") ;;
        OTSRV01) VM_SCRIPTS+=("OT-SRV01/ot-srv01_install.sh") ;;
        *) die "Unknown optional component: $component" ;;
    esac
    selected[$component]=1
done

# Reject invalid roles/addresses before any host setup. Master is Single VM only.
components=(OPNSENSE GUACVM KALI01 VULNSRV01)
if [[ "$CYBERLAB_NETWORK_MODE" == sonic ]]; then
    components+=(SONIC)
fi
for component in VULNSRV02 KALI02 APPSRV01 CLIENT01 WAZUH TPOT MRNOBODY OTSRV01; do
    if [[ -n "${selected[$component]:-}" ]]; then components+=("$component"); fi
done
export GUACVM_COMPONENTS
GUACVM_COMPONENTS="$(IFS=,; printf '%s' "${components[*]}")"
# Derive this flag from this invocation, never an old tmux environment.
# Sprint-1 opt-in prepares only the mobile network, not an Android component.
# Android stays Single-only until console/network acceptance in a real lab.
export CYBERLAB_MOBILE_ENABLED="${CYBERLAB_MOBILE_ENABLED:-0}"
[[ "$CYBERLAB_MOBILE_ENABLED" == 0 || "$CYBERLAB_MOBILE_ENABLED" == 1 ]] || die "CYBERLAB_MOBILE_ENABLED must be 0 or 1."
export CYBERLAB_OT_ENABLED=0
if [[ "$CYBERLAB_MOBILE_ENABLED" == 1 ]]; then export CYBERLAB_OT_ENABLED=1; fi
if [[ -n "${selected[OTSRV01]:-}" ]]; then export CYBERLAB_OT_ENABLED=1; fi

if [[ -n "${selected[MRNOBODY]:-}" ]]; then
    case "$MRNOBODY_ROLE" in
        standalone) MRNOBODY_MASTER_URL="" ;;
        agent)
            if [[ -n "$MRNOBODY_MASTER_URL" ]]; then
                MRNOBODY_MASTER_URL="$(python3 installer_menu.py master-url "$MRNOBODY_MASTER_URL")" ||
                    die "Invalid MrNobody Master address."
            fi
            ;;
        *) die "MRNOBODY_ROLE must be standalone or agent (Master is Single VM only)." ;;
    esac
fi

# Validate per-VM hardware overrides before any configuration or host setup.
# HDD retains each VM installer's existing resize semantics (+SIZE).
RESOURCE_KEYS=(OPNSENSE GUACVM KALI01 KALI02 VULNSRV01 VULNSRV02
               APPSRV01 CLIENT01 WAZUH TPOT01 MRNOBODY OTSRV01 SONIC)
HARDWARE_SETTINGS=()
export SONIC_CPU=4
for resource_key in "${RESOURCE_KEYS[@]}"; do
    for resource_type in CPU MEM HDD; do
        setting="${resource_key}_${resource_type}"
        HARDWARE_SETTINGS+=("$setting")
        if [[ -v "$setting" ]]; then
            value="${!setting}"
            if [[ "$resource_type" == "HDD" ]]; then
                [[ "$value" =~ ^[1-9][0-9]*[GMT]$ ]] ||
                    die "$setting must be a positive size such as 32G."
            else
                [[ "$value" =~ ^[1-9][0-9]*$ ]] ||
                    die "$setting must be a positive integer (MEM is in MB)."
            fi
            export "$setting"
        fi
    done
done

# Validate the complete plan before writing logs/configuration or running setup.
missing=()
if [[ "$CYBERLAB_MOBILE_ENABLED" == 1 ]]; then
    [[ -s MOBILE/network.py ]] || missing+=(MOBILE/network.py)
fi
if [[ "$CYBERLAB_OT_ENABLED" == 1 ]]; then
    for script in OT-SRV01/lan3.py OT-SRV01/prepare_userdata.py OT-SRV01/register_connection.py OT-SRV01/OT-SRV01_userdata.yaml OT-SRV01/connections.json SONIC/big_network.py SONIC/guest_config.py SONIC/switch_ports.py SONIC/port-plan.json; do
        [[ -s "$script" ]] || missing+=("$script")
    done
fi
if [[ "$CYBERLAB_NETWORK_MODE" == sonic ]]; then
    for script in SONIC/SONIC_installer.sh SONIC/big_network.py SONIC/network.sh SONIC/install.py SONIC/serial_bootstrap.py SONIC/guest_config.py SONIC/port-plan.json SONIC/progress.py SONIC/switch_ports.py SONIC/cleanup.py; do
        [[ -s "$script" ]] || missing+=("$script")
    done
fi
for script in installer_menu.py repo.sh open-vswitch-pre.sh open-vswitch.sh \
    open-vswitch-last.sh OPNSENSE/generate_config.sh "$GUAC_CONFIG" \
    "$OPNSENSE" "${VM_SCRIPTS[@]}"; do
    [[ -f "$script" && -s "$script" ]] || missing+=("$script")
done
if [[ "$CYBERLAB_NETWORK_MODE" == sonic ]]; then
    python3 SONIC/big_network.py validate || die "Invalid SONiC hardware/cable settings."
fi
if (( ${#missing[@]} )); then
    printf '[ERROR] Required deployment files are missing or empty:\n' >&2
    printf '  %s\n' "${missing[@]}" >&2
    die "Deployment stopped before making changes. Restore the required lab-aware scripts first."
fi
[[ "$EUID" -eq 0 ]] || die "Run as root on the Proxmox host."
for command_name in bash python3 pvesh tee; do
    require_command "$command_name"
done
SESSION="deploy-all"
# A fresh host gets tmux from prepare_host. Still reject an existing deployment
# before making changes when tmux is already available.
if command -v tmux >/dev/null 2>&1 && tmux has-session -t "$SESSION" 2>/dev/null; then
    die "tmux session '$SESSION' already exists. Attach with: tmux attach -t $SESSION"
fi

# Keep the cluster-wide existing-lab check used by install.sh.
inventory="$(pvesh get /cluster/resources --type vm --output-format json)" ||
    die "Cannot check existing VMs; deployment stopped."
python3 - "$LABCOUNT" "$inventory" <<'PY'
import json
import re
import sys

count = int(sys.argv[1])
resources = json.loads(sys.argv[2])
if not isinstance(resources, list):
    raise SystemExit("Invalid VM inventory; deployment stopped.")
conflicts = []
for vm in resources:
    name = str(vm.get("name", ""))
    match = re.match(r"^lab(\d+)[-_]", name, re.IGNORECASE)
    if match and 1 <= int(match.group(1)) <= count:
        conflicts.append(f"{vm.get('vmid', '?')}: {name}")
if conflicts:
    raise SystemExit(
        "Existing VMs/containers found in the selected labs:\n"
        + "\n".join(conflicts)
        + "\nDeployment stopped. No existing VMs will be replaced."
    )
PY

mkdir -p LOGS
exec > >(tee -a deploy.log) 2>&1
trap 'result=$?; printf "[ERROR] Deployment failed at line %s (exit %s). See deploy.log.\n" "$LINENO" "$result" >&2; exit "$result"' ERR

log "Preparing $SPEC deployment: $LABCOUNT lab(s)."
for ((lab = 1; lab <= LABCOUNT; lab++)); do
    log "Configuring OPNsense and Guacamole for lab$lab."
    bash OPNSENSE/generate_config.sh "$lab"
    bash "$GUAC_CONFIG" "$lab"
done

# Collect the one shared Master address in the foreground, after all IP choices.
# Nothing in the tmux worker may ask for an address.
if [[ -n "${selected[MRNOBODY]:-}" && "$MRNOBODY_ROLE" == agent && -z "$MRNOBODY_MASTER_URL" ]]; then
    MRNOBODY_MASTER_URL="$(python3 installer_menu.py master-url)" ||
        die "MrNobody Slave/Agent requires a Master IP/URL before deployment."
fi

log "Preparing repository, packages and Open vSwitch."
bash repo.sh
prepare_host
# Verify package setup supplied tmux before network setup or VM installation.
require_command tmux
bash open-vswitch-pre.sh
for ((lab = 1; lab <= LABCOUNT; lab++)); do
    bash open-vswitch.sh "$lab"
    if [[ "$CYBERLAB_OT_ENABLED" == 1 && "$CYBERLAB_NETWORK_MODE" == ovs ]]; then
        python3 OT-SRV01/lan3.py --lab "$lab" --apply
        if [[ "$CYBERLAB_MOBILE_ENABLED" == 1 ]]; then python3 MOBILE/network.py bridge --lab "$lab" --apply; fi
    fi
done
bash open-vswitch-last.sh
if [[ "$CYBERLAB_NETWORK_MODE" == sonic ]]; then
    log "Preparing fixed SONiC cables; switch installations will run in tmux."
    SONIC_RESERVED_VMIDS="$(python3 SONIC/big_network.py prepare --labs "$LABCOUNT" --ports "${SONIC_PORTS:-20}")"
    export SONIC_RESERVED_VMIDS
fi

# Finish every OPNsense installer in the foreground before starting other VMs.
for ((lab = 1; lab <= LABCOUNT; lab++)); do
    log "Installing OPNsense for lab$lab."
    bash "$OPNSENSE" "$lab"
done

# Build one sequential worker. Quote paths/arguments rather than interpolating
# user choices into executable shell text. All paths resolve from SCRIPT_DIR.
printf -v worker 'set -Eeuo pipefail\ncd -- %q\nexec > >(tee -a deploy.log) 2>&1\n' "$SCRIPT_DIR"
worker+=$'trap \'result=$?; if (( result == 0 )); then echo "[+] CyberLab deployment completed."; else echo "[ERROR] Background deployment failed (exit $result). See deploy.log." >&2; fi\' EXIT\n'
for ((lab = 1; lab <= LABCOUNT; lab++)); do
    if [[ "$CYBERLAB_NETWORK_MODE" == sonic ]]; then
        for lan in 1; do
            printf -v worker '%sprintf %q\nbash %q %q %q %q\n' "$worker" \
                "[+] lab${lab}: SONiC 20-port switch / VLAN 100,200,300\\n" "$SCRIPT_DIR/SONIC/SONIC_installer.sh" "$lab" "$lan" "$GUACVM_COMPONENTS"
        done
    fi
    for script in "${VM_SCRIPTS[@]}"; do
        printf -v worker '%sprintf %q\nbash %q %q\n' "$worker" \
            "[+] lab${lab}: ${script}\\n" "$SCRIPT_DIR/$script" "$lab"
    done
done

# An existing tmux server may retain old environment values. Pass the settings
# selected by install.sh explicitly, clearing stale values when they are unset.
settings=(SPEC LABCOUNT GUACVM_COMPONENTS LINUX_IMG KALI_IMG OPNSENSE_IMG_URL
          CYBERLAB_OT_ENABLED CYBERLAB_MOBILE_ENABLED
          CYBERLAB_NETWORK_MODE SONIC_RESERVED_VMIDS SONIC_IMAGE SONIC_IMAGE_SHA256 SONIC_PORTS SONIC_NEW_SWITCH SONIC_MANAGEMENT_IP
          UBUNTU2604_IMG UBUNTU2604_SHA256 WAZUH_BOOT_TIMEOUT
          WAZUH_ML_ENABLED WAZUH_ML_TARGET_HOST
          OPNSENSE_VERSION LOCAL LVM BRIDGE MRNOBODY_ROLE MRNOBODY_MASTER_URL
          "${HARDWARE_SETTINGS[@]}")
worker_env=(env)
for setting in "${settings[@]}"; do
    worker_env+=(-u "$setting")
done
for setting in "${settings[@]}"; do
    if [[ -v "$setting" ]]; then
        worker_env+=("$setting=${!setting}")
    fi
done
tmux new-session -d -s "$SESSION" "${worker_env[@]}" bash -c "$worker"

log "Remaining VM installations started in tmux ($SPEC, $LABCOUNT lab(s))."
log "Attach: tmux attach -t $SESSION"
log "Follow the log: tail -f $SCRIPT_DIR/deploy.log"


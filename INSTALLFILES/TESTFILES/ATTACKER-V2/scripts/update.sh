#!/usr/bin/env bash

set -euo pipefail

#
# MrNobody Update Engine
#
# Shared update engine for:
#   - CLI
#   - Web GUI
#
# Source:
#   https://github.com/EUD-cyber/eud-cyber
#

INSTALL_DIR="${NORDIC_BASE_DIR:-/opt/nordic-attack}"

GITHUB_RAW_BASE="https://raw.githubusercontent.com/EUD-cyber/eud-cyber/main/INSTALLFILES/TESTFILES/ATTACKER-V2"
REMOTE_MANIFEST_URL="${GITHUB_RAW_BASE}/update-manifest.txt"

TMP_DIR=""
DOWNLOAD_DIR=""
BACKUP_DIR=""

CHANGED=0
NEW=0
UNCHANGED=0
FAILED=0

NGINX_CHANGED=0
SYSTEMD_CHANGED=0
WEB_CHANGED=0
CLI_CHANGED=0
AGENT_CHANGED=0
AGENT_WAS_ACTIVE=0
AGENT_UNIT_INSTALLED=0
JOBS_UNIT_INSTALLED=0
JOBS_WAS_ACTIVE=0
JOBS_WAS_ENABLED=0

UPDATE_STARTED=0


# ============================================================
# CLEANUP
# ============================================================

cleanup() {
    if [[ -n "${TMP_DIR:-}" && -d "$TMP_DIR" ]]; then
        rm -rf "$TMP_DIR"
    fi
}

trap cleanup EXIT


# ============================================================
# LOGGING
# ============================================================

log() {
    printf '%s\n' "$*"
}

die() {
    log
    log "ERROR: $*"
    exit 1
}


# ============================================================
# REQUIREMENTS
# ============================================================

command -v curl >/dev/null 2>&1 || die "curl is required"
command -v sha256sum >/dev/null 2>&1 || die "sha256sum is required"
command -v install >/dev/null 2>&1 || die "install is required"
command -v find >/dev/null 2>&1 || die "find is required"

[[ -d "$INSTALL_DIR" ]] || \
    die "MrNobody installation not found: $INSTALL_DIR"


# Share the campaign lock. Updating while a campaign runs is rejected.
mkdir -p "$INSTALL_DIR/runtime"
exec 9>>"$INSTALL_DIR/runtime/execution.lock"
flock -n 9 || die "An execution is running. Stop or finish it before updating."

retire_old_code() {
    if [[ -f "$INSTALL_DIR/web/retired_files.py" ]]; then
        python3 "$INSTALL_DIR/web/retired_files.py" || die "Retired-file cleanup failed; rerun mrnobody update. User data was preserved."
    fi
}

# ============================================================
# TEMPORARY WORKSPACE
# ============================================================

TMP_DIR="$(mktemp -d)"

REMOTE_MANIFEST="${TMP_DIR}/update-manifest.txt"
DOWNLOAD_DIR="${TMP_DIR}/files"
# Retain rollback files after this process exits. No credentials or registry
# files are distributed by the manifest or overwritten by this updater.
BACKUP_DIR="$(mktemp -d /var/backups/mrnobody-update.XXXXXXXX)"

mkdir -p \
    "$DOWNLOAD_DIR" \
    "$BACKUP_DIR"


# ============================================================
# HEADER
# ============================================================

log "========================================"
log " MrNobody Update"
log "========================================"
log
log "Installation: $INSTALL_DIR"
log "Backup: $BACKUP_DIR"
log
log "Checking GitHub..."


# ============================================================
# DOWNLOAD MANIFEST
# ============================================================

curl \
    --fail \
    --silent \
    --show-error \
    --location \
    "$REMOTE_MANIFEST_URL" \
    -o "$REMOTE_MANIFEST" \
    || die "Could not download update manifest"

[[ -s "$REMOTE_MANIFEST" ]] || \
    die "Downloaded manifest is empty"


# ============================================================
# COMPARE FILES
# ============================================================

log
log "Checking files..."
log

while IFS='|' read -r EXPECTED_HASH RELATIVE_PATH; do

    [[ -z "${EXPECTED_HASH:-}" ]] && continue
    [[ "$EXPECTED_HASH" == \#* ]] && continue
    [[ -z "${RELATIVE_PATH:-}" ]] && continue

    #
    # Basic path safety.
    #
    if [[ "$RELATIVE_PATH" == /* || "$RELATIVE_PATH" == *".."* ]]; then
        die "Unsafe path in manifest: $RELATIVE_PATH"
    fi

    LOCAL_FILE="${INSTALL_DIR}/${RELATIVE_PATH}"
    TEMP_FILE="${DOWNLOAD_DIR}/${RELATIVE_PATH}"

    if [[ ! -f "$LOCAL_FILE" ]]; then

        printf 'NEW      %s\n' "$RELATIVE_PATH"
        ((NEW+=1))

    else

        LOCAL_HASH="$(sha256sum "$LOCAL_FILE" | awk '{print $1}')"

        if [[ "$LOCAL_HASH" == "$EXPECTED_HASH" ]]; then

            printf 'MATCH    %s\n' "$RELATIVE_PATH"
            ((UNCHANGED+=1))
            continue

        else

            printf 'CHANGED  %s\n' "$RELATIVE_PATH"
            ((CHANGED+=1))

        fi
    fi

    mkdir -p "$(dirname "$TEMP_FILE")"

    #
    # Download NEW or CHANGED file.
    #
    curl \
        --fail \
        --silent \
        --show-error \
        --location \
        "${GITHUB_RAW_BASE}/${RELATIVE_PATH}" \
        -o "$TEMP_FILE" \
        || {
            printf 'FAILED   %s\n' "$RELATIVE_PATH"
            ((FAILED+=1))
            continue
        }

    #
    # Verify downloaded file.
    #
    DOWNLOADED_HASH="$(sha256sum "$TEMP_FILE" | awk '{print $1}')"

    if [[ "$DOWNLOADED_HASH" != "$EXPECTED_HASH" ]]; then

        printf 'BAD HASH %s\n' "$RELATIVE_PATH"

        ((FAILED+=1))

        rm -f "$TEMP_FILE"
    fi

done < "$REMOTE_MANIFEST"


# ============================================================
# UPDATE SUMMARY
# ============================================================

log
log "----------------------------------------"
log "Update check complete"
log
printf 'New:       %d\n' "$NEW"
printf 'Changed:   %d\n' "$CHANGED"
printf 'Unchanged: %d\n' "$UNCHANGED"
printf 'Failed:    %d\n' "$FAILED"
log "----------------------------------------"

if (( FAILED > 0 )); then
    die "Update aborted because one or more files failed validation"
fi

# Check before the no-change exit: this also repairs PDF support when an older
# updater installed the new files without knowing about this dependency.
if [[ -f "${DOWNLOAD_DIR}/web/report_exports.py" || -f "${INSTALL_DIR}/web/report_exports.py" ]] &&
   ! /usr/bin/python3 -c 'import reportlab' >/dev/null 2>&1; then
    log "Installing PDF export support (python3-reportlab)..."
    apt-get update || die "Could not refresh PDF dependency packages"
    apt-get install -y python3-reportlab || die "Could not install python3-reportlab"
    /usr/bin/python3 -c 'import reportlab' || die "PDF dependency validation failed"
fi

is_agent_deployment() {
    python3 - "$INSTALL_DIR/web" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
try:
    from deployment_config import load_deployment_config
    config = load_deployment_config()
    valid = config.role == "agent" and config.config_status == "loaded"
except (ImportError, OSError, ValueError):
    valid = False
raise SystemExit(0 if valid else 1)
PY
}

install_agent_unit() {
    is_agent_deployment || return 0
    local source="$INSTALL_DIR/systemd/mrnobody-agent.service"
    local target="/etc/systemd/system/mrnobody-agent.service"
    [[ -f "$source" ]] || { log "Agent unit is missing; rerun mrnobody update."; return 1; }
    if ! cmp -s "$source" "$target"; then
        mkdir -p "$BACKUP_DIR/system/systemd" || return $?
        if [[ -e "$target" || -L "$target" ]]; then
            cp -a "$target" "$BACKUP_DIR/system/systemd/mrnobody-agent.service" || return $?
        fi
        AGENT_UNIT_INSTALLED=1
        if ! install -m 0644 "$source" "$target" || ! systemctl daemon-reload; then
            # Also restore the unit in the no-code-change repair path, where
            # the full updater rollback function has not been defined yet.
            rm -f "$target"
            if [[ -e "$BACKUP_DIR/system/systemd/mrnobody-agent.service" || -L "$BACKUP_DIR/system/systemd/mrnobody-agent.service" ]]; then
                cp -a "$BACKUP_DIR/system/systemd/mrnobody-agent.service" "$target" || return $?
            fi
            AGENT_UNIT_INSTALLED=0
            systemctl daemon-reload >/dev/null 2>&1 || true
            return 1
        fi
    fi
    if python3 "$INSTALL_DIR/web/agent_client.py" --bootstrap; then
        systemctl enable --now mrnobody-agent.service || return $?
        log "Persistent agent identity ready; automatic registration enabled."
    else
        log "Agent configuration required; identity was not overwritten. See docs/mrnobody-agent-client.md."
    fi
}

restore_jobs_unit() {
    (( JOBS_UNIT_INSTALLED == 1 )) || return 0
    systemctl stop mrnobody-agent-jobs.service >/dev/null 2>&1 || true
    systemctl disable mrnobody-agent-jobs.service >/dev/null 2>&1 || true
    rm -f /etc/systemd/system/mrnobody-agent-jobs.service
    if [[ -f "$BACKUP_DIR/system/systemd/mrnobody-agent-jobs.service" ]]; then
        cp -a "$BACKUP_DIR/system/systemd/mrnobody-agent-jobs.service" /etc/systemd/system/mrnobody-agent-jobs.service || return $?
    fi
    systemctl daemon-reload || return $?
    (( JOBS_WAS_ENABLED == 0 )) || systemctl enable mrnobody-agent-jobs.service || return $?
    (( JOBS_WAS_ACTIVE == 0 )) || systemctl start mrnobody-agent-jobs.service || return $?
    JOBS_UNIT_INSTALLED=0
}

install_jobs_unit() {
    python3 - "$INSTALL_DIR/web" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
try:
    from deployment_config import load_deployment_config
    config = load_deployment_config()
    valid = config.role == 'agent' and config.config_status == 'loaded' and getattr(config,'lab_mode',False)
except (ImportError, OSError, ValueError):
    valid = False
raise SystemExit(0 if valid else 1)
PY
    local selected=$?
    (( selected == 0 )) || return 0
    [[ -f /etc/mrnobody/agent.json ]] || return 1
    mkdir -p "$INSTALL_DIR/runtime" "$INSTALL_DIR/state" "$INSTALL_DIR/logs" "$INSTALL_DIR/reports" || return $?
    local source="$INSTALL_DIR/systemd/mrnobody-agent-jobs.service"
    local target="/etc/systemd/system/mrnobody-agent-jobs.service"
    [[ -f "$source" ]] || return 1
    mkdir -p "$BACKUP_DIR/system/systemd" || return $?
    if [[ -e "$target" || -L "$target" ]]; then
        cp -a "$target" "$BACKUP_DIR/system/systemd/mrnobody-agent-jobs.service" || return $?
    fi
    systemctl is-active --quiet mrnobody-agent-jobs.service && JOBS_WAS_ACTIVE=1 || true
    systemctl is-enabled --quiet mrnobody-agent-jobs.service && JOBS_WAS_ENABLED=1 || true
    JOBS_UNIT_INSTALLED=1
    if ! install -m 0644 "$source" "$target" || ! systemctl daemon-reload || ! systemctl enable --now mrnobody-agent-jobs.service; then
        restore_jobs_unit || return $?
        return 1
    fi
    log "Explicit Lab Mode: allowlisted P01/P11 job polling enabled. No job was enqueued."
}

provision_lab_control() {
    return 0  # Compatibility: open Lab Mode has no control key to provision.
}

repair_nginx_config() {
    provision_lab_control || return $?
    # Download hashes describe the runtime copy, not the active nginx copy.
    # Also reload equal files: an older updater may have missed activation.
    local source="$INSTALL_DIR/nginx/nordic-incident.conf"
    if [[ -f "$INSTALL_DIR/web/lab_mode.py" ]]; then
        mkdir -p "$BACKUP_DIR/system/nginx" || return $?
        python3 "$INSTALL_DIR/web/lab_mode.py" nginx "$source" "$BACKUP_DIR/system/nginx/rendered.conf" || return $?
        source="$BACKUP_DIR/system/nginx/rendered.conf"
    fi
    local target="/etc/nginx/sites-available/nordic-incident.conf"
    local saved="$BACKUP_DIR/system/nginx/nordic-incident.conf.repair"
    local changed=0 existed=0
    [[ -f "$source" ]] || return 0
    command -v nginx >/dev/null 2>&1 || return 1
    if ! cmp -s "$source" "$target"; then
        mkdir -p "$(dirname "$saved")" || return $?
        if [[ -e "$target" || -L "$target" ]]; then
            cp -a "$target" "$saved" || return $?
            existed=1
        fi
        changed=1
    fi
    log "Validating and activating the installed nginx configuration..."
    if (( changed == 0 )) || install -m 0644 "$source" "$target"; then
        if nginx -t && systemctl reload nginx; then
            return 0
        fi
    fi
    log "nginx activation failed; restoring the previous configuration."
    if (( changed == 1 )); then
        if (( existed == 1 )); then
            cp -a "$saved" "$target" || return $?
        else
            rm -f "$target" || return $?
        fi
        nginx -t && systemctl reload nginx || true
    fi
    return 1
}

if (( NEW == 0 && CHANGED == 0 )); then

    log
    retire_old_code
    install_agent_unit || die "Agent service repair failed; backup: $BACKUP_DIR"
    install_jobs_unit || die "Job worker repair failed; backup: $BACKUP_DIR"
    repair_nginx_config || die "nginx repair failed; backup: $BACKUP_DIR"
    if [[ -f "$INSTALL_DIR/web/lab_mode.py" ]] && python3 - "$INSTALL_DIR/web" <<'PY'
import sys
sys.path.insert(0,sys.argv[1])
from deployment_config import load_deployment_config
raise SystemExit(0 if load_deployment_config().lab_mode else 1)
PY
    then
        systemctl restart nordic-incident-web.service || die "Lab web configuration reload failed"
    fi
    log "MrNobody is already up to date."

    exit 0
fi


# ============================================================
# VALIDATE DOWNLOADS
# ============================================================

log
log "Validating downloaded files..."
log

#
# Shell
#
while IFS= read -r -d '' FILE; do

    case "$FILE" in

        *.sh)

            printf 'BASH     %s\n' \
                "${FILE#${DOWNLOAD_DIR}/}"

            bash -n "$FILE" || \
                die "Shell validation failed: ${FILE#${DOWNLOAD_DIR}/}"

            ;;

    esac

done < <(
    find "$DOWNLOAD_DIR" \
        -type f \
        -print0
)

#
#
# Validate MrNobody CLI.
#
if [[ -f "${DOWNLOAD_DIR}/scripts/mrnobody" ]]; then

    #
    # Normalize possible Windows CRLF line endings.
    #
    sed -i 's/\r$//' \
        "${DOWNLOAD_DIR}/scripts/mrnobody"

    printf 'BASH     %s\n' "scripts/mrnobody"

    bash -n "${DOWNLOAD_DIR}/scripts/mrnobody" || \
        die "Shell validation failed: scripts/mrnobody"

fi

#
# Python
#
while IFS= read -r -d '' FILE; do

    case "$FILE" in

        *.py)

            printf 'PYTHON   %s\n' \
                "${FILE#${DOWNLOAD_DIR}/}"

            python3 -m py_compile "$FILE" || \
                die "Python validation failed: ${FILE#${DOWNLOAD_DIR}/}"

            ;;

    esac

done < <(
    find "$DOWNLOAD_DIR" \
        -type f \
        -print0
)


# ============================================================
# PRE-VALIDATE NGINX
# ============================================================

if [[ -f "${DOWNLOAD_DIR}/nginx/nordic-incident.conf" ]]; then

    log
    log "Nginx configuration update detected."

    command -v nginx >/dev/null 2>&1 || \
        die "nginx is required for this update"

    NGINX_CHANGED=1
fi


# ============================================================
# DETECT SYSTEMD UPDATE
# ============================================================

if [[ -f "${DOWNLOAD_DIR}/systemd/nordic-incident-web.service" ]]; then

    log
    log "Systemd service update detected."

    SYSTEMD_CHANGED=1
fi


# ============================================================
# DETECT WEB UPDATE
# ============================================================

if find "$DOWNLOAD_DIR/web" \
    -type f \
    -print \
    -quit \
    2>/dev/null \
    | grep -q .
then
    WEB_CHANGED=1
fi


# ============================================================
# DETECT CLI UPDATE
# ============================================================

if [[ -f "${DOWNLOAD_DIR}/scripts/mrnobody" ]]; then

    log
    log "MrNobody CLI update detected."

    CLI_CHANGED=1
fi

# Track active agents for code reload/rollback. Lab bootstrap above also repairs
# disabled agents; Master/standalone must never activate the unit.
capture_agent_state() {
    if (( AGENT_CHANGED != 1 )); then
        return 0
    fi
    if is_agent_deployment
    then
        if systemctl is-active --quiet mrnobody-agent.service; then
            AGENT_WAS_ACTIVE=1
        fi
        if [[ -f "$INSTALL_DIR/systemd/mrnobody-agent-jobs.service" ]] && systemctl is-active --quiet mrnobody-agent-jobs.service; then
            JOBS_WAS_ACTIVE=1
        fi
    fi
}

restart_updated_agent() {
    if (( AGENT_CHANGED == 1 && AGENT_WAS_ACTIVE == 1 )); then
        log "Reloading the already active MrNobody agent..."
        systemctl daemon-reload || return $?
        systemctl restart mrnobody-agent.service || return $?
        systemctl is-active --quiet mrnobody-agent.service || return $?
        if (( ${JOBS_WAS_ACTIVE:-0} == 1 )); then
            systemctl restart mrnobody-agent-jobs.service || return $?
            systemctl is-active --quiet mrnobody-agent-jobs.service || return $?
        fi
    fi
}

for agent_file in web/agent_client.py web/agent_jobs.py web/remote_job_spec.py web/remote_discovery.py web/remote_phases.py web/lab_mode.py web/deployment_config.py web/master_registry.py systemd/mrnobody-agent.service systemd/mrnobody-agent-jobs.service; do
    if [[ -f "$DOWNLOAD_DIR/$agent_file" ]]; then
        AGENT_CHANGED=1
    fi
done
capture_agent_state

# ============================================================
# CREATE BACKUP
# ============================================================

log
log "Creating rollback backup..."

while IFS= read -r -d '' TEMP_FILE; do

    RELATIVE_PATH="${TEMP_FILE#${DOWNLOAD_DIR}/}"
    LOCAL_FILE="${INSTALL_DIR}/${RELATIVE_PATH}"

    if [[ -f "$LOCAL_FILE" ]]; then

        BACKUP_FILE="${BACKUP_DIR}/install/${RELATIVE_PATH}"

        mkdir -p "$(dirname "$BACKUP_FILE")"

        cp -a \
            "$LOCAL_FILE" \
            "$BACKUP_FILE"

        printf 'BACKUP   %s\n' "$RELATIVE_PATH"
    fi

done < <(
    find "$DOWNLOAD_DIR" \
        -type f \
        -print0
)

#
# Backup active nginx configuration.
#
if (( NGINX_CHANGED == 1 )); then

    if [[ -f /etc/nginx/sites-available/nordic-incident.conf ]]; then

        mkdir -p "${BACKUP_DIR}/system/nginx"

        cp -a \
            /etc/nginx/sites-available/nordic-incident.conf \
            "${BACKUP_DIR}/system/nginx/nordic-incident.conf"
    fi
fi

#
# Backup active systemd unit.
#
if (( SYSTEMD_CHANGED == 1 )); then

    if [[ -f /etc/systemd/system/nordic-incident-web.service ]]; then

        mkdir -p "${BACKUP_DIR}/system/systemd"

        cp -a \
            /etc/systemd/system/nordic-incident-web.service \
            "${BACKUP_DIR}/system/systemd/nordic-incident-web.service"
    fi
fi


#
# Backup active MrNobody CLI.
#
if (( CLI_CHANGED == 1 )); then

    if [[ -f /usr/local/bin/mrnobody ]]; then

        mkdir -p "${BACKUP_DIR}/system/cli"

        cp -a \
            /usr/local/bin/mrnobody \
            "${BACKUP_DIR}/system/cli/mrnobody"
    fi
fi

# ============================================================
# ROLLBACK FUNCTION
# ============================================================

rollback() {

    local rc="${1:-1}"

    set +e

    log
    log "========================================"
    log " UPDATE FAILED - STARTING ROLLBACK"
    log "========================================"
    log

    #
    # Restore MrNobody files.
    #
    if [[ -d "${BACKUP_DIR}/install" ]]; then

        while IFS= read -r -d '' BACKUP_FILE; do

            RELATIVE_PATH="${BACKUP_FILE#${BACKUP_DIR}/install/}"
            TARGET_FILE="${INSTALL_DIR}/${RELATIVE_PATH}"

            mkdir -p "$(dirname "$TARGET_FILE")"

            cp -a \
                "$BACKUP_FILE" \
                "$TARGET_FILE"

            printf 'RESTORED %s\n' "$RELATIVE_PATH"

        done < <(
            find "${BACKUP_DIR}/install" \
                -type f \
                -print0
        )
    fi

    #
    # Remove NEW files that did not exist before the update.
    #
    while IFS= read -r -d '' TEMP_FILE; do

        RELATIVE_PATH="${TEMP_FILE#${DOWNLOAD_DIR}/}"

        if [[ ! -f "${BACKUP_DIR}/install/${RELATIVE_PATH}" ]]; then

            rm -f \
                "${INSTALL_DIR}/${RELATIVE_PATH}"

            printf 'REMOVED  %s\n' "$RELATIVE_PATH"
        fi

    done < <(
        find "$DOWNLOAD_DIR" \
            -type f \
            -print0
    )

    #
    # Restore nginx.
    #
    if [[ -f "${BACKUP_DIR}/system/nginx/nordic-incident.conf" ]]; then

        cp -a \
            "${BACKUP_DIR}/system/nginx/nordic-incident.conf" \
            /etc/nginx/sites-available/nordic-incident.conf
    fi

    #
    # Restore systemd service.
    #
    if [[ -f "${BACKUP_DIR}/system/systemd/nordic-incident-web.service" ]]; then

        cp -a \
            "${BACKUP_DIR}/system/systemd/nordic-incident-web.service" \
            /etc/systemd/system/nordic-incident-web.service
    fi

    #
    # Restore MrNobody CLI.
    #
    if (( CLI_CHANGED == 1 )); then

        if [[ -f "${BACKUP_DIR}/system/cli/mrnobody" ]]; then

            cp -a \
                "${BACKUP_DIR}/system/cli/mrnobody" \
                /usr/local/bin/mrnobody

            chmod 0755 \
                /usr/local/bin/mrnobody

        else

            #
            # CLI did not exist before this update.
            #
            rm -f \
                /usr/local/bin/mrnobody

        fi
    fi

    if (( AGENT_UNIT_INSTALLED == 1 )); then
        rm -f /etc/systemd/system/mrnobody-agent.service
        if [[ -e "$BACKUP_DIR/system/systemd/mrnobody-agent.service" || -L "$BACKUP_DIR/system/systemd/mrnobody-agent.service" ]]; then
            cp -a "$BACKUP_DIR/system/systemd/mrnobody-agent.service" /etc/systemd/system/mrnobody-agent.service
        fi
    fi

    restore_jobs_unit >/dev/null 2>&1 || log "Job worker unit restore failed; inspect the backup."

    systemctl daemon-reload \
        >/dev/null 2>&1 || true

    nginx -t \
        >/dev/null 2>&1 || true

    systemctl restart \
        nordic-incident-web.service \
        >/dev/null 2>&1 || true

    systemctl reload nginx \
        >/dev/null 2>&1 || true

    log
    restart_updated_agent >/dev/null 2>&1 || log "Agent restart after rollback failed; check mrnobody-agent.service."

    log "Rollback completed."
    log "Previous MrNobody installation restored."
    log

    exit "$rc"
}


# ============================================================
# INSTALL UPDATE
# ============================================================

UPDATE_STARTED=1

log
log "Installing updates..."

while IFS= read -r -d '' TEMP_FILE; do

    RELATIVE_PATH="${TEMP_FILE#${DOWNLOAD_DIR}/}"
    TARGET_FILE="${INSTALL_DIR}/${RELATIVE_PATH}"

    mkdir -p "$(dirname "$TARGET_FILE")"

    install \
        -m 0644 \
        "$TEMP_FILE" \
        "$TARGET_FILE" \
        || rollback $?

    #
    # Executable files.
    #
    case "$RELATIVE_PATH" in

        scripts/*.sh|scripts/mrnobody|scenarios/*.sh)

            chmod 0755 "$TARGET_FILE" \
                || rollback $?

            ;;

    esac

    printf 'UPDATED  %s\n' "$RELATIVE_PATH"

done < <(
    find "$DOWNLOAD_DIR" \
        -type f \
        -print0
)


# ============================================================
# ACTIVATE MRNOBODY CLI UPDATE
# ============================================================

if (( CLI_CHANGED == 1 )); then

    log
    log "Installing MrNobody CLI..."

    install \
        -m 0755 \
        "${INSTALL_DIR}/scripts/mrnobody" \
        /usr/local/bin/mrnobody \
        || rollback $?

fi


# ============================================================
# ACTIVATE SYSTEMD UPDATE
# ============================================================

if (( SYSTEMD_CHANGED == 1 )); then

    log
    log "Installing systemd service..."

    install \
        -m 0644 \
        "${INSTALL_DIR}/systemd/nordic-incident-web.service" \
        /etc/systemd/system/nordic-incident-web.service \
        || rollback $?

    systemctl daemon-reload \
        || rollback $?

fi


# ============================================================
# ACTIVATE NGINX UPDATE
# ============================================================

if (( NGINX_CHANGED == 1 )); then

    log
    log "Installing nginx configuration..."

    ACTIVE_NGINX_SOURCE="${INSTALL_DIR}/nginx/nordic-incident.conf"
    if [[ -f "$INSTALL_DIR/web/lab_mode.py" ]]; then
        python3 "$INSTALL_DIR/web/lab_mode.py" nginx "$ACTIVE_NGINX_SOURCE" "$TMP_DIR/nginx-active.conf" || rollback $?
        ACTIVE_NGINX_SOURCE="$TMP_DIR/nginx-active.conf"
    fi

    install \
        -m 0644 \
        "$ACTIVE_NGINX_SOURCE" \
        /etc/nginx/sites-available/nordic-incident.conf \
        || rollback $?

    nginx -t \
        || rollback $?
fi


# ============================================================
# RESTART SERVICES
# ============================================================

if (( SYSTEMD_CHANGED == 1 || WEB_CHANGED == 1 )); then

    log
    log "Restarting MrNobody web service..."

    systemctl restart \
        nordic-incident-web.service \
        || rollback $?
fi

if (( NGINX_CHANGED == 1 )); then

    log
    log "Reloading nginx..."

    systemctl reload nginx \
        || rollback $?
fi


# ============================================================
# HEALTH CHECK
# ============================================================

if (( SYSTEMD_CHANGED == 1 || WEB_CHANGED == 1 || NGINX_CHANGED == 1 )); then

    log
    log "Checking MrNobody health..."

    sleep 2

    curl \
        --insecure \
        --fail \
        --silent \
        --show-error \
        --max-time 10 \
        https://127.0.0.1/api/health \
        >/dev/null \
        || rollback $?

    log "Health check successful."
fi


# ============================================================
# COMPLETE
# ============================================================

provision_lab_control || rollback $?
install_agent_unit || rollback $?
install_jobs_unit || rollback $?
restart_updated_agent || rollback $?
if (( NGINX_CHANGED == 0 )); then
    repair_nginx_config || rollback $?
fi

# Retire only after activation and health checks: rollback can still use old code.
retire_old_code

log
log "========================================"
log " MrNobody update completed"
log "========================================"
log

printf 'New files:     %d\n' "$NEW"
printf 'Changed files: %d\n' "$CHANGED"

log
log "State, logs, runtime and reports were preserved."

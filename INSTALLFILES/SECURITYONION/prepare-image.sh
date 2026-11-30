#!/usr/bin/env bash
# Run ONCE inside a fully configured Security Onion standalone VM, before backup.
set -Eeuo pipefail
[[ "$EUID" == 0 ]] || { echo 'Run as root inside the appliance.' >&2; exit 1; }
IMAGE_ID="${1:-}"
VERSION="${2:-}"
[[ "$IMAGE_ID" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$ && "$VERSION" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$ ]] || {
  echo 'Usage: prepare-image.sh <unique-image-id> <installed-security-onion-version>' >&2; exit 1;
}
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
test -f /root/success
test ! -f /root/failure
test -f /opt/so/saltstack/local/pillar/minions/"$(hostname -s | tr '[:upper:]' '[:lower:]')_standalone.sls" || {
  echo 'Expected a configured standalone node. Verify /opt/so/saltstack/local/pillar/minions/.' >&2; exit 1;
}
dnf install -y qemu-guest-agent cloud-init
mkdir -p /etc/cloud/cloud.cfg.d
# Set these in the prepared image: user-data alone cannot disable early network setup.
cat > /etc/cloud/cloud.cfg.d/99-cyberlab-preserve-securityonion.cfg <<'EOF'
preserve_hostname: true
manage_etc_hosts: false
network:
  config: disabled
EOF
systemctl enable cloud-init-local.service cloud-init.service cloud-config.service cloud-final.service
systemctl enable --now qemu-guest-agent
install -m 755 "$SCRIPT_DIR/health.py" /usr/local/sbin/cyberlab-securityonion-health
mkdir -p /etc/cyberlab
python3 - "$IMAGE_ID" "$VERSION" <<'PY'
import json, pathlib, sys
pathlib.Path('/etc/cyberlab/securityonion-image.json').write_text(json.dumps(
    dict(schema=1, image_id=sys.argv[1], version=sys.argv[2])) + '\n')
PY
/usr/local/sbin/cyberlab-securityonion-health
cloud-init clean --logs
echo 'Image contract validated. Shut down and create a stopped vzdump backup on Proxmox.'

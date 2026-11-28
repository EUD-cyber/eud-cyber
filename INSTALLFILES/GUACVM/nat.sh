#!/usr/bin/env bash
set -Eeuo pipefail

# Persistent forwarding configuration is managed as JSON, never shell source.
# New installations have no default VM mappings. Manifest/Settings additions,
# edits and removals are stored by the same host helper used by this command.
APP_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
case "${1:-}" in
  apply|remove|status)
    exec /usr/bin/python3 "$APP_DIR/scripts/nat_manager.py" "$1"
    ;;
  *)
    echo "Usage: sudo $0 {apply|status|remove}" >&2
    exit 1
    ;;
esac

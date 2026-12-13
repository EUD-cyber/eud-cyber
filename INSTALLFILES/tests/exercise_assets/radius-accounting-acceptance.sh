#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
LAB="$ROOT/INSTALLFILES/DOCKERFILES/RADIUS-ACCOUNTING"
WORK=$(mktemp -d)
cp -a "$LAB/." "$WORK/"
cd "$WORK"
export COMPOSE_PROJECT_NAME="accounting-ci-$$"
export RADIUS_LAB_SECRET
RADIUS_LAB_SECRET=$(openssl rand -hex 24)
cleanup() {
    result=$?
    if [ "$result" -ne 0 ]; then
        docker compose logs --no-color radius 2>&1 | sed "s/${RADIUS_LAB_SECRET}/[redacted]/g" || true
    fi
    docker compose down -v --remove-orphans
    return "$result"
}
trap cleanup EXIT
docker compose config --quiet
docker compose up --build -d --wait radius
for phase in start interim stop; do
    docker compose run --rm -T nas < "$phase.txt" > "$phase.out"
    grep -q 'Received Accounting-Response' "$phase.out"
done
docker compose exec -T radius sh -c 'cat /var/log/freeradius/radacct/*/detail-*' > before.txt
for status in Start Interim-Update Stop; do
    grep -q "Acct-Status-Type = $status" before.txt
done
test "$(grep -c 'Acct-Session-Id = "cyberlab-session-001"' before.txt)" = 3
if docker compose run --rm -T -e RADIUS_LAB_SECRET=wrong-lab-secret nas < start.txt > rejected.out 2>&1; then
    echo 'Wrong-secret accounting request was unexpectedly accepted' >&2
    exit 1
fi
docker compose exec -T radius sh -c 'cat /var/log/freeradius/radacct/*/detail-*' > after.txt
cmp before.txt after.txt
echo 'Accounting acceptance: three persisted statuses, replies and rejected wrong secret passed.'

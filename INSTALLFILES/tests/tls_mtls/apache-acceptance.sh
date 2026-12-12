#!/bin/bash
# Disposable Linux Docker acceptance; never changes the checked-out runtime.
set -euo pipefail
root=$(cd "$(dirname "$0")/../../.." && pwd)
work=$(mktemp -d)
project="cyberlab-tls-mtls-test-$$"
stack="$work/INSTALLFILES/DOCKERFILES/TLS-MTLS"
client="$work/INSTALLFILES/TESTFILES/TLS-MTLS"
cleanup() {
    if [ -d "$stack/runtime" ]; then
        (cd "$stack" && docker compose -p "$project" --profile setup run --rm \
            --entrypoint chown cert-init -R "$(id -u):$(id -g)" /lab/runtime) || true
    fi
    if [ -d "$stack" ]; then
        (cd "$stack" && docker compose -p "$project" down --remove-orphans) || true
    fi
    rm -rf -- "$work"
}
trap cleanup EXIT
mkdir -p "$work/INSTALLFILES/DOCKERFILES" "$work/INSTALLFILES/TESTFILES"
cp -R "$root/INSTALLFILES/DOCKERFILES/TLS-MTLS" "$stack"
cp -R "$root/INSTALLFILES/TESTFILES/TLS-MTLS" "$client"
# Refuse a copied running lab: acceptance always starts with unimported identity.
test ! -e "$stack/runtime"
test ! -e "$client/certs"
test ! -e "$client/client-identity"
cd "$stack"
export LAB_BIND_IP=127.0.0.1
docker compose -p "$project" config --quiet
docker compose -p "$project" build
docker compose -p "$project" --profile setup run --rm cert-init
docker compose -p "$project" --profile setup run --rm --entrypoint chown cert-init \
    -R "$(id -u):$(id -g)" /lab/runtime/export
cp -R runtime/export "$client/certs"
docker compose -p "$project" run --rm --no-deps apache httpd -t
docker compose -p "$project" up -d apache
ready=false
for attempt in $(seq 1 20); do
    if python3 "$client/client.py" tls --host 127.0.0.1 > "$work/tls.log" 2>&1; then
        ready=true
        break
    fi
    sleep 1
done
if [ "$ready" != true ]; then cat "$work/tls.log"; exit 1; fi
grep -q CYBERLAB-TLS-MTLS "$work/tls.log"
if python3 "$client/client.py" mtls --host 127.0.0.1 > "$work/before.log" 2>&1; then
    echo 'mTLS unexpectedly accepted a client before import' >&2; exit 1
fi
grep -q REJECTED: "$work/before.log"
# TLS 1.3 peers may observe an alert or TCP reset depending on close timing.
if grep -q 'HTTP/1.1 200' "$work/before.log"; then exit 1; fi
python3 "$client/client.py" import
python3 "$client/client.py" mtls --host 127.0.0.1 > "$work/after.log"
grep -q CYBERLAB-TLS-MTLS "$work/after.log"
if python3 "$client/client.py" mtls --host 127.0.0.1 --no-cert > "$work/no-cert.log" 2>&1; then
    echo 'mTLS unexpectedly accepted negative control after import' >&2; exit 1
fi
if python3 "$client/client.py" tls --host 127.0.0.1 --name wrong.lab.test > "$work/name.log" 2>&1; then
    echo 'TLS unexpectedly accepted a mismatched server name' >&2; exit 1
fi
test -s "$client/session.keys"
docker compose -p "$project" logs apache > "$work/apache.log"
grep -q client_verify=SUCCESS "$work/apache.log"
grep -q client_cn=lab-client "$work/apache.log"
docker compose -p "$project" --profile setup run --rm --entrypoint openssl cert-init \
    pkcs12 -in /lab/runtime/export/client.p12 -passin pass:lab-only -info -noout
echo 'PASS: actual Apache TLS/mTLS, import, negative controls, session keys and P12 bundle.'

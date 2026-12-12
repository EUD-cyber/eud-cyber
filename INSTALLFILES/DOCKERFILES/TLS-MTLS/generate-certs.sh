#!/bin/sh
set -eu
umask 077
root=/lab/runtime
ip=${LAB_SERVER_IP:-192.168.2.25}
case "$ip" in ''|*[!0-9.]*) echo 'LAB_SERVER_IP must be an IPv4 address' >&2; exit 1 ;; esac
if [ -e "$root/ca" ] || [ -e "$root/server" ] || [ -e "$root/export" ]; then
    echo 'Certificates already exist. Stop the lab and archive runtime before resetting.' >&2
    exit 1
fi
mkdir -p "$root/ca" "$root/server" "$root/export"
openssl req -x509 -newkey rsa:2048 -nodes -sha256 -days 30 \
    -subj '/CN=CyberLab mTLS CA' \
    -addext 'basicConstraints=critical,CA:TRUE,pathlen:0' \
    -addext 'keyUsage=critical,keyCertSign,cRLSign' \
    -keyout "$root/ca/ca-key.pem" -out "$root/ca/ca.pem"
openssl req -new -newkey rsa:2048 -nodes -subj '/CN=mtls.lab.test' \
    -keyout "$root/server/server-key.pem" -out "$root/ca/server.csr"
cat > "$root/ca/server.ext" <<EOF
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=DNS:mtls.lab.test,DNS:localhost,IP:127.0.0.1,IP:$ip
subjectKeyIdentifier=hash
authorityKeyIdentifier=keyid,issuer
EOF
openssl x509 -req -in "$root/ca/server.csr" -CA "$root/ca/ca.pem" \
    -CAkey "$root/ca/ca-key.pem" -set_serial 2 -days 30 -sha256 \
    -extfile "$root/ca/server.ext" -out "$root/server/server.pem"
openssl req -new -newkey rsa:2048 -nodes -subj '/CN=lab-client' \
    -keyout "$root/export/client-key.pem" -out "$root/ca/client.csr"
cat > "$root/ca/client.ext" <<'EOF'
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature
extendedKeyUsage=clientAuth
subjectKeyIdentifier=hash
authorityKeyIdentifier=keyid,issuer
EOF
openssl x509 -req -in "$root/ca/client.csr" -CA "$root/ca/ca.pem" \
    -CAkey "$root/ca/ca-key.pem" -set_serial 3 -days 30 -sha256 \
    -extfile "$root/ca/client.ext" -out "$root/export/client.pem"
cp "$root/ca/ca.pem" "$root/server/ca.pem"
cp "$root/ca/ca.pem" "$root/export/ca.pem"
# Identity only: do not add a CA to the browser's trust store via this bundle.
openssl pkcs12 -export -in "$root/export/client.pem" -inkey "$root/export/client-key.pem" \
    -name lab-client -passout pass:lab-only -out "$root/export/client.p12"
openssl verify -CAfile "$root/ca/ca.pem" -purpose sslserver "$root/server/server.pem"
openssl verify -CAfile "$root/ca/ca.pem" -purpose sslclient "$root/export/client.pem"
echo 'Certificates generated for 30 days. Export only runtime/export to the lab client.'

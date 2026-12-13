#!/bin/bash
set -euo pipefail
mkdir -p /run/frr /var/log/frr
chown frr:frr /run/frr /var/log/frr
printf 'frr defaults traditional\nservice integrated-vtysh-config\n' > /etc/frr/frr.conf
chown frr:frr /etc/frr/frr.conf
/usr/lib/frr/frrinit.sh start
exec sleep infinity

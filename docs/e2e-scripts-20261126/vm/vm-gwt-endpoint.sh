#!/bin/bash
# Read the public HTTPS identity from the installed Main over the VM control channel.
set -euo pipefail
pid=$(systemctl show -p MainPID --value kura.service)
test "$pid" -gt 1
test "$(basename "$(readlink "/proc/$pid/exe")")" = java
test "$(readlink "/proc/$pid/fd/9")" = /run/kura-key-service/writers/lease.lock
ss -ltnp '( sport = :443 )' | grep -F "pid=$pid," >/dev/null
address=$(ip -4 route get "${1:?expected gateway route destination}" | awk '{for(i=1;i<NF;i++) if($i=="src"){print $(i+1); exit}}')
test -n "$address"
certs=$(timeout 15 openssl s_client -connect 127.0.0.1:443 -showcerts </dev/null 2>/dev/null)
openssl x509 -outform PEM <<< "$certs"
printf 'GWT-ADDRESS %s\n' "$address"
printf 'GWT-MACHINE %s\n' "$(sha256sum /etc/machine-id | cut -d' ' -f1)"

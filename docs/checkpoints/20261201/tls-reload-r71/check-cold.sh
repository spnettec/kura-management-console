#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
ids=($(cut -d' ' -f1 "$e/identity.txt"))
test "${#ids[@]}" = 2
verify(){ test "$(docker inspect -f '{{index .Config.Labels "com.yofc.acceptance.run"}}' "$1")" = r71-tls; }
verify "${ids[0]}"; verify "${ids[1]}"
ident(){ docker inspect -f '{{.Id}} {{.Image}} {{range .Mounts}}{{.Name}}={{.Destination}}{{end}} {{.State.StartedAt}}' "${ids[@]}"; }
ident > "$e/after-hot.txt"
cmp "$e/identity.txt" "$e/after-hot.txt"
gen=$(jq -er .operation "$e/verified.json")
csr=$(jq -er .csr "$e/verified.json")
proof(){ docker exec "${ids[0]}" sh -ec 'cd /var/lib/kura-management-console; stat -c "Root=%d:%i" .; sha256sum tls-runtime-active.json "tls-operations/$1.intent.json" "tls-operations/$1.receipt.json" "server-csr-requests/$2/request.csr" "server-csr-requests/$2/certificate.pem"; cmp "server-csr-requests/$2/server.key" tls-generations/*/server.key; cmp "server-csr-requests/$2/certificate.pem" tls-generations/*/server.pem; stat -c "CSR private key uid=%u mode=%a" "server-csr-requests/$2/server.key"' sh "$gen" "$csr"; }
proof > "$e/before-cold.txt"
docker restart "${ids[0]}" > /dev/null
for i in $(seq 1 60); do curl --retry 0 -fsS --cacert "$r/private/pki/server-ca.pem" https://localhost:22571/health/live >/dev/null 2>&1 && break; sleep 1; done
curl -fsS --cacert "$r/private/pki/server-ca.pem" https://localhost:22571/health/live
proof > "$e/after-cold.txt"
cmp "$e/before-cold.txt" "$e/after-cold.txt"
ident > "$e/cold-containers.txt"
test "$(tail -1 "$e/cold-containers.txt")" = "$(tail -1 "$e/after-hot.txt")"
test "$(head -1 "$e/cold-containers.txt")" != "$(head -1 "$e/after-hot.txt")"
for port in 22571 22572; do
 openssl s_client -connect "127.0.0.1:$port" -servername localhost -CAfile "$r/private/pki/server-ca.pem" -verify_return_error -verify_hostname localhost -showcerts < /dev/null > "$r/private/peer-$port.txt" 2>&1 || true
 grep -Eq 'Verify return code: 0 \(ok\)|Verification: OK' "$r/private/peer-$port.txt"
 fp=$(openssl x509 -in "$r/private/peer-$port.txt" -outform DER | shasum -a 256 | awk '{print $1}')
 test "$fp" = "$(jq -er .newFingerprint "$e/verified.json")"
 echo "$port $fp" >> "$e/cold-peers.txt"
done
for id in "${ids[@]}"; do verify "$id"; docker stop "$id" >/dev/null; test "$(docker inspect -f '{{.State.Status}}' "$id")" = exited; done
docker inspect -f '{{.Id}} {{.State.Status}} {{.State.ExitCode}}' "${ids[@]}" > "$e/parked.txt"

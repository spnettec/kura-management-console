#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
base=$(dirname "$r")
workspace=$(dirname "$base")
cd "$workspace"
e="$r/evidence"
record() {
    local action=$1 rc=0
    shift
    "$@" > "$e/$action.log" 2>&1 || rc=$?
    printf '%s\t%s\n' "$action" "$rc" >> "$e/exit-codes.tsv"
    if ((rc)); then tail -18 "$e/$action.log"; fi
    return "$rc"
}
record scene bash "$r/control/scene.sh" create
id=$(cat "$e/id")
record relay docker cp "$r/control/relay.py" "$id:/srv/yofc-r195/relay.py"
bash "$r/control/prepare.sh"
record gwt-auth bash "$base/asset-clone-r187/control/wait-auth.sh" "$id"
record endpoint docker exec -i "$id" bash -s -- 127.0.0.1 < "$workspace/kura-management-console/docs/e2e-scripts-20261126/vm/vm-gwt-endpoint.sh"
awk '/^GWT-/{exit} {print}' "$e/endpoint.log" > "$e/gwt-https.pem"
record recovery-certificate docker exec "$id" bash -ec 'set -o pipefail; openssl s_client -connect 127.0.0.1:9443 -servername localhost -showcerts </dev/null 2>/dev/null | openssl x509 -outform PEM'
cp "$e/recovery-certificate.log" "$e/recovery.pem"
record installed-payload docker exec -i "$id" python3 -B - < "$r/control/installed.py"
awk -F '\t' '$1=="PAYLOAD" || $1=="TOTALS"' "$e/installed-payload.log" > "$e/installed-payload.tsv"
expected=$(cat "$base/handoff-capacity-r191/evidence/core-key-service-source.sha256")
actual=$(docker exec "$id" sha256sum /opt/eclipse/kura/bin/kura_key_service.py | awk '{print $1}')
test "$expected" = "$actual"
printf 'installed-key-service\t0\n' >> "$e/exit-codes.tsv"

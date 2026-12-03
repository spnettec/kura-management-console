#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
p="$r/private"
cid=$(cat "$e/center-id")
pg=$(cat "$e/pg-id")
root=/var/lib/kura-management-console
origin=$(cat "$e/origin")
port=${origin##*:}
setup=$(jq -er '.actions[]|select(.kind=="initialize")|.id' "$e/browser-complete.json")
installation=$(jq -er '.installationId' "$e/browser-prepare.json")
[[ "$setup" =~ ^[0-9a-f-]{36}$ && "$installation" =~ ^[0-9a-f-]{36}$ ]]
dc(){ docker --context orbstack "$@"; }
record(){ printf '%s\t%s\n' "$1" "$2" >> "$e/exit-codes.tsv"; }
expected='r193-published-identity volume:yofc-r193-published-identity-state=/var/lib/kura-management-console'
test "$(dc inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{range .Mounts}}{{.Type}}:{{.Name}}={{.Destination}}{{end}}' "$cid")" = "$expected"
sample(){
    local phase=$1
    dc exec -u console "$cid" stat -c 'root=%d:%i mode=%a uid=%u' "$root" > "$e/$phase-root.txt"
    cmp "$e/root-baseline.txt" "$e/$phase-root.txt"
    dc exec -u console "$cid" bash -ec 'set -o pipefail; cd /var/lib/kura-management-console; for folder in setup server-csr-requests; do test -d "$folder"; find "$folder" -type f -print0; done | sort -z | while IFS= read -r -d "" name; do sha256sum "$name"; stat -c "inode=%i mode=%a owner=%u file=%n" "$name"; done' > "$e/$phase-original-private-stamps.tsv"
    cmp <(awk '!/setup\/session\.json$/{print}' "$e/bootstrap-before.tsv") \
        <(awk '!/setup\/session\.json$/{print}' "$e/$phase-original-private-stamps.tsv")
    dc exec -u console "$cid" bash -ec 'set -o pipefail; cd /var/lib/kura-management-console; sha256sum console-config-active.json setup-operations/*.json; find installation-generations -type f -print0 | sort -z | xargs -0 sha256sum' > "$e/$phase-configured-stamps.tsv"
    dc exec -u console "$cid" cat "$root/console-config-active.json" | jq '{operationId,digest,schemaVersion}' > "$e/$phase-selection.json"
    dc exec -u console "$cid" cat "$root/setup-operations/$setup.receipt.json" | jq '{operationId,digest,schemaVersion}' > "$e/$phase-original-receipt.json"
    cmp "$e/$phase-selection.json" "$e/$phase-original-receipt.json"
    dc exec "$pg" psql -U r193_console -d r193_console -v ON_ERROR_STOP=1 -Atc "select installation_id,setup_operation_id from mgmt_console_installation; select username,tenant_id,role from mgmt_users; select system_identifier from pg_control_system()" > "$e/$phase-db.txt"
    test "$(sed -n '1p' "$e/$phase-db.txt")" = "$installation|$setup"
    test "$(sed -n '2p' "$e/$phase-db.txt")" = 'r193-installer-admin|r193-tenant|admin'
    test "$(wc -l < "$e/$phase-db.txt" | tr -d ' ')" = 3
    curl -fsS --max-time 7 --cacert "$p/issuer.pem" "$origin/health/ready" > "$e/$phase-ready.json"
    jq -e '.status=="ready"' "$e/$phase-ready.json" >/dev/null
    openssl s_client -connect "127.0.0.1:$port" -servername localhost </dev/null 2>/dev/null | openssl x509 -outform DER > "$e/$phase-leaf.der"
    printf 'live_server_certificate_sha256\t%s\n' "$(shasum -a 256 "$e/$phase-leaf.der" | awk '{print $1}')" > "$e/$phase-public-tls.tsv"
    test "$(cut -f2 "$e/$phase-public-tls.tsv")" = "$(jq -r .original.certificateFingerprint "$e/browser-prepare.json")"
    dc inspect -f '{{.Id}} {{.Image}} {{.State.StartedAt}} {{.State.Pid}}' "$cid" > "$e/$phase-process.tsv"
}
sample configured-before-restart
record original-installed-roots 0
rc=0
dc exec -u console "$cid" /usr/local/bin/yofc-management-console installation-credential > "$e/retired-credential.log" 2>&1 || rc=$?
test "$rc" = 1
grep -F 'already configured; the installer credential is retired' "$e/retired-credential.log"
record original-bootstrap-credential-retired 1
dc stop -s SIGINT -t 30 "$cid" >/dev/null
test "$(dc inspect -f '{{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}}' "$cid")" = 'exited 0 false'
record configured-stop-before-cold-read 0
dc start "$cid" >/dev/null
for i in {1..40}; do if curl -fsS --max-time 4 --cacert "$p/issuer.pem" "$origin/health/ready" >/dev/null 2>&1; then break; fi; sleep 1; done
sample configured-after-restart
for record_type in root.txt original-private-stamps.tsv configured-stamps.tsv selection.json original-receipt.json db.txt ready.json public-tls.tsv; do
    cmp "$e/configured-before-restart-$record_type" "$e/configured-after-restart-$record_type"
done
! cmp -s "$e/configured-before-restart-process.tsv" "$e/configured-after-restart-process.tsv"
record configured-cold-native-continuity 0

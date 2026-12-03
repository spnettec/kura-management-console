#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
p="$r/private"
label=r194-active-tls
state=/var/lib/kura-management-console
image=$(awk '$1=="image"{print $2}' "$e/image-lineage.tsv")
cid=$(cat "$e/center-id")
pg=$(cat "$e/pg-id")
volume=$(cat "$e/center-volume")
origin=$(cat "$e/origin")
op=$(jq -er .operation "$e/verified.json")
request=$(jq -er .csr "$e/verified.json")
setup=$(jq -er .initialization.operationId "$e/verified.json")
installation=$(jq -er .installationId "$e/browser-recovered-setup.json")
expected_root=$(awk '{sub(/^root=/,"",$1);print $1}' "$e/root-baseline.txt")
uuid='^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$'
[[ "$op" =~ $uuid && "$request" =~ $uuid && "$setup" =~ $uuid && "$installation" =~ $uuid ]]
dc(){ docker --context orbstack "$@"; }
record(){ printf '%s\t%s\n' "$1" "$2" >> "$e/exit-codes.tsv"; }
state_of(){ dc inspect -f '{{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}}' "$cid"; }
root_vol() {
    local access=$1
    shift
    local mount="type=volume,source=$volume,target=$state,volume-nocopy"
    if [[ "$access" == ro ]]; then mount="$mount,readonly"; fi
    dc run --rm --network none -i --user 999:999 --mount "$mount" \
        --label "org.yofc.kura.fixture=$label" --entrypoint /bin/bash "$image" "$@"
}
test "$volume" = yofc-r194-active-tls-state
test "$(dc volume inspect -f '{{index .Labels "org.yofc.kura.fixture"}}' "$volume")" = "$label"
test "$(dc inspect -f '{{.Id}} {{.Image}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{range .Mounts}}{{.Type}}:{{.Name}}={{.Destination}}{{end}}' "$cid")" = "$cid $image $label volume:$volume=$state"
test "$(dc ps -aq --no-trunc --filter "volume=$volume")" = "$cid"
test "$(dc inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{range .Mounts}}{{.Name}} {{.Destination}}{{end}}' "$pg")" = "$label yofc-r194-active-tls-db /var/lib/postgresql/data"
test "$(dc inspect -f '{{range $name,$value := .NetworkSettings.Networks}}{{$name}}{{end}}' "$cid")" = yofc-r194-active-tls-net

dc exec -u console "$cid" cat "$state/tls-runtime-active.json" > "$e/active-selector.json"
gen=$(jq -er --arg op "$op" 'select(.id==$op) | .tls.id' "$e/active-selector.json")
[[ "$gen" =~ $uuid ]]
leaf="tls-generations/$gen/server.pem"
quarantine=".r194-fault-retention/$gen.server.pem"
db_query='select installation_id,setup_operation_id from mgmt_console_installation; select username,tenant_id,role from mgmt_users; select system_identifier from pg_control_system()'
sample_db(){
    dc exec "$pg" psql -U r194_console -d r194_console -v ON_ERROR_STOP=1 -Atc "$db_query" > "$e/$1-db.txt"
    test "$(sed -n '1p' "$e/$1-db.txt")" = "$installation|$setup"
    test "$(sed -n '2p' "$e/$1-db.txt")" = 'r194-installer-admin|r194-tenant|admin'
    test "$(wc -l < "$e/$1-db.txt" | tr -d ' ')" = 3
}
snapshot(){
    root_vol ro -s -- "$state" "$expected_root" "$gen" "$op" "$request" "$setup" <<'GUEST'
set -euo pipefail
cd "$1"
test "$(stat -c %d:%i .)" = "$2"
stat -c 'root=%d:%i mode=%a uid=%u' .
for required in "tls-operations/$4.intent.json" "tls-operations/$4.receipt.json" "tls-generations/$3/server.key" \
    "installation-generations/$6/server.pem" "setup-operations/$6.receipt.json"; do test -f "$required"; done
{
    printf '%s\n' console-config-active.json tls-runtime-active.json
    find "tls-generations/$3" "installation-generations/$6" "server-csr-requests/$5" tls-operations setup-operations -type f
} | sort | while IFS= read -r f; do
    printf '%s\t%s\t%s\n' "$f" "$(stat -c '%d:%i mode=%a owner=%u' "$f")" "$(sha256sum "$f" | cut -d' ' -f1)"
done
GUEST
}
move(){
    root_vol rw -s -- "$state" "$expected_root" "$1" "$2" "$op" <<'GUEST'
set -euo pipefail
cd "$1"
test "$(stat -c %d:%i .)" = "$2"
grep -Fq "$5" tls-runtime-active.json
case "$4" in .r194-fault-retention/*) mkdir -m 0700 .r194-fault-retention ;; esac
test -f "$3" && test ! -L "$3" && test ! -e "$4" && test ! -L "$4"
before=$(stat -c %d:%i "$3")
hash=$(sha256sum "$3" | cut -d' ' -f1)
mv -T -- "$3" "$4"
test "$(stat -c %d:%i "$4")" = "$before"
test ! -e "$3"
printf '%s\t%s\t%s\t%s\n' "$3" "$4" "$before" "$hash"
GUEST
}
curl -fsS --max-time 7 --cacert "$p/gateway-issuer.pem" "$origin/health/ready" > "$e/before-ready.json"
sample_db before
dc inspect -f '{{.Id}} {{.State.StartedAt}} {{.State.Pid}}' "$cid" > "$e/before-process.tsv"
dc stop -s SIGINT -t 30 "$cid" >/dev/null
test "$(state_of)" = 'exited 0 false'
record graceful-stop-before-injection 0
snapshot > "$e/before-stamps.tsv"
move "$leaf" "$quarantine" > "$e/quarantined-leaf.tsv"
record isolate-active-leaf-in-place 0
start_rc=0
dc start "$cid" > "$e/fault-start-cli.txt" 2>&1 || start_rc=$?
record docker-start-fault-command "$start_rc"
for i in {1..25}; do
    state_value=$(state_of)
    [[ "$state_value" != running* ]] && break
    sleep 1
done
printf '%s\n' "$(state_of)" > "$e/fault-container-state.txt"
dc logs --timestamps "$cid" > "$e/fault-native.log" 2>&1
test "$(cat "$e/fault-container-state.txt")" = 'exited 1 false'
record configured-console-process-rejected-fault 1
https_rc=0
curl -fsS --max-time 5 --cacert "$p/gateway-issuer.pem" "$origin/health/ready" > "$e/fault-readiness.log" 2>&1 || https_rc=$?
test "$https_rc" -ne 0
record fault-loopback-https-unavailable "$https_rc"
snapshot > "$e/fault-stamps.tsv"
awk -F '\t' -v leaf="$leaf" '$1!=leaf' "$e/before-stamps.tsv" | cmp - "$e/fault-stamps.tsv"
sample_db fault
cmp "$e/before-db.txt" "$e/fault-db.txt"
record baseline-generation-and-original-receipts-preserved-during-rejection 0
move "$quarantine" "$leaf" > "$e/restored-leaf.tsv"
snapshot > "$e/restored-before-start-stamps.tsv"
cmp "$e/before-stamps.tsv" "$e/restored-before-start-stamps.tsv"
record exact-original-leaf-restored-before-start 0
dc start "$cid" >/dev/null
record same-console-cold-start 0
for i in {1..32}; do
    if curl -fsS --max-time 5 --cacert "$p/gateway-issuer.pem" "$origin/health/ready" > "$e/restored-ready.json" 2>/dev/null; then break; fi
    sleep 1
done
cmp "$e/before-ready.json" "$e/restored-ready.json"
record actual-cold-ready 0
snapshot > "$e/restored-after-start-stamps.tsv"
sample_db restored
cmp "$e/before-db.txt" "$e/restored-db.txt"
dc inspect -f '{{.Id}} {{.State.StartedAt}} {{.State.Pid}}' "$cid" > "$e/restored-process.tsv"
! cmp -s "$e/before-process.tsv" "$e/restored-process.tsv"
cmp "$e/before-stamps.tsv" "$e/restored-after-start-stamps.tsv"
record same-original-configuration-tls-and-db-after-restart 0

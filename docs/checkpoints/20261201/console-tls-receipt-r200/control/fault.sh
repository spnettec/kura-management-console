#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
p="$r/private"
label=r200-tls-receipt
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
test "$volume" = yofc-r200-tls-receipt-state
test "$(dc volume inspect -f '{{index .Labels "org.yofc.kura.fixture"}}' "$volume")" = "$label"
test "$(dc inspect -f '{{.Id}} {{.Image}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{range .Mounts}}{{.Type}}:{{.Name}}={{.Destination}}{{end}}' "$cid")" = "$cid $image $label volume:$volume=$state"
test "$(dc ps -aq --no-trunc --filter "volume=$volume")" = "$cid"
test "$(dc inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{range .Mounts}}{{.Name}} {{.Destination}}{{end}}' "$pg")" = "$label yofc-r200-tls-receipt-db /var/lib/postgresql/data"
test "$(dc inspect -f '{{range $name,$value := .NetworkSettings.Networks}}{{$name}}{{end}}' "$cid")" = yofc-r200-tls-receipt-net

dc exec -u console "$cid" cat "$state/tls-runtime-active.json" > "$e/active-selector.json"
gen=$(jq -er --arg op "$op" 'select(.id==$op) | .tls.id' "$e/active-selector.json")
[[ "$gen" =~ $uuid ]]
receipt="tls-operations/$op.receipt.json"
quarantine=".r200-fault-retention/$op.original.json"
wrong_saved=".r200-fault-retention/$op.nonmatching.json"
db_query='select installation_id,setup_operation_id from mgmt_console_installation; select username,tenant_id,role from mgmt_users; select system_identifier from pg_control_system()'
sample_db(){
    dc exec "$pg" psql -U r200_console -d r200_console -v ON_ERROR_STOP=1 -Atc "$db_query" > "$e/$1-db.txt"
    test "$(sed -n '1p' "$e/$1-db.txt")" = "$installation|$setup"
    test "$(sed -n '2p' "$e/$1-db.txt")" = 'r200-installer-admin|r200-tenant|admin'
    test "$(wc -l < "$e/$1-db.txt" | tr -d ' ')" = 3
}
snapshot(){
    root_vol ro -s -- "$state" "$expected_root" "$gen" "$op" "$request" "$setup" <<'GUEST'
set -euo pipefail
cd "$1"
test "$(stat -c %d:%i .)" = "$2"
stat -c 'root=%d:%i mode=%a uid=%u' .
for required in "tls-operations/$4.intent.json" "tls-generations/$3/server.pem" "tls-generations/$3/server.key" \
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
case "$4" in .r200-fault-retention/*) mkdir -p -m 0700 .r200-fault-retention ;; esac
test -f "$3" && test ! -L "$3" && test ! -e "$4" && test ! -L "$4"
before=$(stat -c %d:%i "$3")
hash=$(sha256sum "$3" | cut -d' ' -f1)
mv -T -- "$3" "$4"
test "$(stat -c %d:%i "$4")" = "$before"
test ! -e "$3"
printf '%s\t%s\t%s\t%s\n' "$3" "$4" "$before" "$hash"
GUEST
}
maintenance(){
    local phase=$1 expected=$2 pattern=$3 rc=0
    dc exec -u console "$cid" /usr/local/bin/yofc-management-console installation-maintenance-check         > "$e/$phase-maintenance.log" 2>&1 || rc=$?
    record "$phase-native-maintenance" "$rc"
    test "$rc" -eq "$expected"
    grep -Fq -- "$pattern" "$e/$phase-maintenance.log"
}
stop_center(){
    dc stop -s SIGINT -t 30 "$cid" >/dev/null
    test "$(state_of)" = 'exited 0 false'
    record "$1-graceful-stop" 0
}
start_ready(){
    dc start "$cid" >/dev/null
    record "$1-docker-start" 0
    for i in {1..32}; do
        if curl -fsS --max-time 5 --cacert "$p/gateway-issuer.pem" "$origin/health/ready" > "$e/$1-ready.json" 2>/dev/null; then break; fi
        sleep 1
    done
    cmp "$e/before-ready.json" "$e/$1-ready.json"
    dc inspect -f '{{.Id}} {{.State.StartedAt}} {{.State.Pid}}' "$cid" > "$e/$1-process.tsv"
    record "$1-https-readiness" 0
}
browser(){
    local rc=0
    node "$r/control/renew.mjs" "$r" "$1" > "$p/browser-$1.log" 2>&1 || rc=$?
    record "$1-real-browser-original-and-tls-peers" "$rc"
    test "$rc" -eq 0
}
curl -fsS --max-time 7 --cacert "$p/gateway-issuer.pem" "$origin/health/ready" > "$e/before-ready.json"
sample_db before
dc inspect -f '{{.Id}} {{.State.StartedAt}} {{.State.Pid}}' "$cid" > "$e/before-process.tsv"
maintenance baseline 0 '{"ok":true}'
dc exec -u console "$cid" cat "$state/$receipt" > "$e/original-activation-receipt.json"
jq -e --arg op "$op" '.operationId==$op and (.expectedGeneration|type=="string")' "$e/original-activation-receipt.json" >/dev/null
other=$(uuidgen | tr A-F a-f)
jq --arg other "$other" '.expectedGeneration=$other' "$e/original-activation-receipt.json" > "$e/nonmatching-activation-receipt.json"
stop_center baseline
snapshot > "$e/before-stamps.tsv"
move "$receipt" "$quarantine" > "$e/quarantined-receipt.tsv"
record quarantine-original-receipt-in-place 0
start_ready missing
maintenance missing 1 'unsettled TLS activation forbids package maintenance'
browser missing
snapshot > "$e/missing-stamps.tsv"
awk -F '\t' -v receipt="$receipt" '$1!=receipt' "$e/before-stamps.tsv" | cmp - "$e/missing-stamps.tsv"
sample_db missing
cmp "$e/before-db.txt" "$e/missing-db.txt"
record missing-no-receipt-synthesis-or-other-mutation 0
stop_center missing
# Construct the guest program from the public test request and fixed shell commands.
root_vol rw -s -- "$state" "$expected_root" "$receipt" "$quarantine" < <(
    printf 'set -euo pipefail
'
    printf 'umask 077
cd "$1"
test "$(stat -c %%d:%%i .)" = "$2"
'
    printf 'test -f "$4" && test ! -L "$4" && test ! -e "$3" && test ! -L "$3"
set -C
'
    printf 'cat > "$3" <<'RECEIPT'
'
    cat "$e/nonmatching-activation-receipt.json"
    printf 'RECEIPT
stat -c "%%a %%u" "$3"
'
) > "$e/nonmatching-mode.txt"
test "$(cat "$e/nonmatching-mode.txt")" = '600 999'
record stage-valid-but-nonmatching-receipt 0
start_ready mismatch
maintenance mismatch 1 'invalid TLS receipt forbids package maintenance'
browser mismatch
snapshot > "$e/mismatch-stamps.tsv"
awk -F '\t' -v receipt="$receipt" '$1!=receipt' "$e/mismatch-stamps.tsv" | cmp - "$e/missing-stamps.tsv"
hash=$(shasum -a 256 "$e/nonmatching-activation-receipt.json" | awk '{print $1}')
grep -F "$receipt" "$e/mismatch-stamps.tsv" | awk -v hash="$hash" '$NF==hash{match_found=1} END{exit !match_found}'
sample_db mismatch
cmp "$e/before-db.txt" "$e/mismatch-db.txt"
record mismatch-exact-fault-record-and-other-state-preserved 0
stop_center mismatch
move "$receipt" "$wrong_saved" > "$e/nonmatching-archived.tsv"
move "$quarantine" "$receipt" > "$e/restored-receipt.tsv"
snapshot > "$e/restored-before-start-stamps.tsv"
cmp "$e/before-stamps.tsv" "$e/restored-before-start-stamps.tsv"
record exact-original-receipt-restored 0
start_ready restored
maintenance restored 0 '{"ok":true}'
browser cold
snapshot > "$e/restored-after-start-stamps.tsv"
cmp "$e/before-stamps.tsv" "$e/restored-after-start-stamps.tsv"
sample_db restored
cmp "$e/before-db.txt" "$e/restored-db.txt"
test "$(cat "$e/"{before,missing,mismatch,restored}-process.tsv | awk '{print $2}' | sort -u | wc -l | tr -d ' ')" = 4
record same-root-four-process-starts-original-data-continuity 0

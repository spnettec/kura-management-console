#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
p="$r/private"
dc(){ docker --context orbstack "$@"; }
record(){ printf '%s\t%s\n' "$1" "$2" >> "$e/exit-codes.tsv"; }
label=r202-tls-material
cid=$(cat "$e/center-id")
pg=$(cat "$e/pg-id")
image=$(awk '$1=="image"{print $2}' "$e/image-lineage.tsv")
volume=yofc-r202-tls-material-state
state=/var/lib/kura-management-console
root=$(awk '{sub(/^root=/,"",$1);print $1}' "$e/root-baseline.txt")
op=$(jq -er .operation "$e/verified.json")
setup=$(jq -er .initialization.operationId "$e/verified.json")
selector=tls-runtime-active.json
gen=$(dc exec -u console "$cid" cat "$state/$selector" | jq -er --arg op "$op" 'select(.id==$op)|.tls.id')
[[ "$gen" =~ ^[0-9a-f-]{36}$ ]]
[[ "$setup" =~ ^[0-9a-f-]{36}$ ]]
test "$(dc volume inspect -f '{{index .Labels "org.yofc.kura.fixture"}}' "$volume")" = "$label"
test "$(dc inspect -f '{{.Id}} {{.Image}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{range .Mounts}}{{.Name}}={{.Destination}}{{end}}' "$cid")" = "$cid $image $label $volume=$state"
test "$(dc ps -aq --no-trunc --filter "volume=$volume")" = "$cid"
test "$(dc inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{range .Mounts}}{{.Name}} {{.Destination}}{{end}}' "$pg")" = "$label yofc-r202-tls-material-db /var/lib/postgresql/data"

root_vol() {
    local access=$1
    shift
    local mount="type=volume,source=$volume,target=$state,volume-nocopy"
    if [[ "$access" == ro ]]; then mount="$mount,readonly"; fi
    dc run --rm --network none -i --user 999:999 --mount "$mount" \
        --label "org.yofc.kura.fixture=$label" --entrypoint /bin/bash "$image" "$@"
}
move() {
    root_vol rw -s -- "$state" "$root" "$1" "$2" "$op" <<'GUEST'
set -euo pipefail
cd "$1"
test "$(stat -c %d:%i .)" = "$2"
test -f "tls-operations/$5.intent.json" && test -f "tls-operations/$5.receipt.json"
case "$4" in .r202-preserved/*) mkdir -p -m 0700 .r202-preserved ;; esac
test -f "$3" && test ! -L "$3" && test ! -e "$4" && test ! -L "$4"
inode=$(stat -c %d:%i "$3")
hash=$(sha256sum "$3" | cut -d' ' -f1)
mv -T -- "$3" "$4"
test "$(stat -c %d:%i "$4")" = "$inode" && test ! -e "$3"
printf '%s\t%s\t%s\t%s\n' "$3" "$4" "$inode" "$hash"
GUEST
}
snapshot() {
    root_vol ro -s -- "$state" "$root" <<'GUEST'
set -euo pipefail
cd "$1"
test "$(stat -c %d:%i .)" = "$2"
stat -c 'root=%d:%i' .
{
  printf '%s\n' console-config-active.json
  test ! -e tls-runtime-active.json -a ! -L tls-runtime-active.json || printf '%s\n' tls-runtime-active.json
  find installation-generations tls-generations tls-operations setup-operations server-csr-requests -type f
} | sort | while IFS= read -r f; do
  if test -L "$f"; then
    printf '%s\t%s\tsymlink=%s\n' "$f" "$(stat -c '%d:%i mode=%a uid=%u' "$f")" "$(readlink "$f")"
  else
    printf '%s\t%s\t%s\n' "$f" "$(stat -c '%d:%i mode=%a uid=%u' "$f")" "$(sha256sum "$f" | cut -d' ' -f1)"
  fi
done
GUEST
}
sample_database() {
    dc exec "$pg" psql -U r202_console -d r202_console -v ON_ERROR_STOP=1 -Atc \
        'select installation_id,setup_operation_id from mgmt_console_installation; select username,tenant_id,role from mgmt_users; select system_identifier from pg_control_system()'
}
stopped(){ test "$(dc inspect -f '{{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}}' "$cid")" = 'exited 0 false'; }
stop_center(){
    dc stop -s SIGINT -t 30 "$cid" >/dev/null
    stopped
    record "$1-graceful-stop" 0
}
ready(){
    local origin attempt
    origin=$(cat "$e/origin")
    for attempt in {1..30}; do
        if curl -fsS --max-time 4 --cacert "$p/gateway-issuer.pem" "$origin/health/ready" > "$e/$1-ready.json" 2>/dev/null; then return 0; fi
        sleep 1
    done
    return 1
}
inject_file(){
    local target=$1 input=$2
    root_vol rw -s -- "$state" "$root" "$target" < <(
        printf 'set -euo pipefail\numask 077\ncd "$1"\ntest "$(stat -c %%d:%%i .)" = "$2"\n'
        printf 'test ! -e "$3" && test ! -L "$3"\nset -C\ncat > "$3" <<\x27MATERIAL\x27\n'
        cat "$input"
        printf '\nMATERIAL\nstat -c "%%a %%u" "$3"\n'
    )
}
ready baseline
sample_database > "$e/baseline-db.txt"
dc exec -u console "$cid" cat "$state/$selector" > "$e/original-selector.json"
stop_center baseline
snapshot > "$e/baseline-stamps.tsv"

for fault in selector-invalid-json selector-dangling-link server-key-missing client-ca-missing server-cert-replaced; do
    case "$fault" in
        selector-*) target=$selector ;;
        server-key-missing) target="tls-generations/$gen/server.key" ;;
        client-ca-missing) target="installation-generations/$setup/client-ca.pem" ;;
        server-cert-replaced) target="tls-generations/$gen/server.pem" ;;
    esac
    saved=".r202-preserved/$fault.original"
    move "$target" "$saved" > "$e/$fault-quarantined.tsv"
    case "$fault" in
        selector-invalid-json)
            printf '{"schemaVersion":' > "$e/invalid-selector.json"
            inject_file "$target" "$e/invalid-selector.json" > "$e/$fault-injected-mode.txt"
            ;;
        selector-dangling-link)
            root_vol rw -s -- "$state" "$root" "$target" <<'GUEST'
set -euo pipefail
cd "$1"
test "$(stat -c %d:%i .)" = "$2"
test ! -e "$3" && test ! -L "$3"
ln -s .r202-preserved/missing-selector.json "$3"
test -L "$3" && test ! -e "$3"
GUEST
            ;;
        server-cert-replaced)
            inject_file "$target" "$p/replacement.pem" > "$e/$fault-injected-mode.txt"
            ;;
    esac
    snapshot > "$e/$fault-injected-stamps.tsv"
    dc start "$cid" >/dev/null
    for attempt in {1..30}; do
        if [[ "$(dc inspect -f '{{.State.Status}}' "$cid")" == exited ]]; then break; fi
        sleep 1
    done
    dc inspect -f '{{.Id}} {{.State.Status}} {{.State.ExitCode}} {{.State.Pid}} {{.State.OOMKilled}}' "$cid" > "$e/$fault-state.tsv"
    test "$(cat "$e/$fault-state.tsv")" = "$cid exited 1 0 false"
    dc logs --tail 8 "$cid" > "$e/$fault-native.log" 2>&1
    record "$fault-native-startup-rejection" 1
    rc=0
    curl -fsS --max-time 4 --cacert "$p/gateway-issuer.pem" "$(cat "$e/origin")/health/live" > "$e/$fault-https.log" 2>&1 || rc=$?
    test "$rc" -ne 0
    record "$fault-https-unavailable" "$rc"
    snapshot > "$e/$fault-after-start-stamps.tsv"
    cmp "$e/$fault-injected-stamps.tsv" "$e/$fault-after-start-stamps.tsv"
    sample_database > "$e/$fault-db.txt"
    cmp "$e/baseline-db.txt" "$e/$fault-db.txt"
    case "$fault" in
        selector-invalid-json|server-cert-replaced)
            move "$target" ".r202-preserved/$fault.fault" > "$e/$fault-evidence-preserved.tsv"
            ;;
        selector-dangling-link)
            root_vol rw -s -- "$state" "$root" "$target" <<'GUEST'
set -euo pipefail
cd "$1"
test "$(stat -c %d:%i .)" = "$2"
test -L "$3" && test "$(readlink "$3")" = .r202-preserved/missing-selector.json
test ! -e .r202-preserved/dangling-selector.fault && test ! -L .r202-preserved/dangling-selector.fault
mv -T -- "$3" .r202-preserved/dangling-selector.fault
test -L .r202-preserved/dangling-selector.fault
GUEST
            ;;
    esac
    move "$saved" "$target" > "$e/$fault-restored.tsv"
    snapshot > "$e/$fault-restored-stamps.tsv"
    cmp "$e/baseline-stamps.tsv" "$e/$fault-restored-stamps.tsv"
    dc start "$cid" >/dev/null
    ready "$fault-restored"
    cmp "$e/baseline-ready.json" "$e/$fault-restored-ready.json"
    dc exec -u console "$cid" /usr/local/bin/yofc-management-console installation-maintenance-check > "$e/$fault-restored-maintenance.json"
    record "$fault-original-files-restored-ready-and-maintenance" 0
    sample_database > "$e/$fault-restored-db.txt"
    cmp "$e/baseline-db.txt" "$e/$fault-restored-db.txt"
    rc=0
    node "$r/control/renew.mjs" "$r" cold > "$p/$fault-browser-cold.log" 2>&1 || rc=$?
    record "$fault-browser-original-and-both-tls" "$rc"
    test "$rc" -eq 0
    mv "$e/browser-cold.json" "$e/$fault-browser-cold.json"
    mv "$e/cold-original-activation.png" "$e/$fault-browser.png"
    stop_center "$fault-restored"
done
snapshot > "$e/final-stamps.tsv"
cmp "$e/baseline-stamps.tsv" "$e/final-stamps.tsv"
record five-faults-same-root-original-state-continuity 0

#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
p="$r/private"
dc(){ docker --context orbstack "$@"; }
record(){ printf '%s\t%s\n' "$1" "$2" >> "$e/exit-codes.tsv"; }
label=r201-tls-selector
old=$(cat "$e/center-id")
pg=$(cat "$e/pg-id")
image=$(awk '$1=="image"{print $2}' "$e/image-lineage.tsv")
volume=yofc-r201-tls-selector-state
state=/var/lib/kura-management-console
root=$(awk '{sub(/^root=/,"",$1);print $1}' "$e/root-baseline.txt")
op=$(jq -er .operation "$e/verified.json")
selector=tls-runtime-active.json
saved=".r201-preserved/$op.selector.json"
replacement=".r201-preserved/old-replacement.selector.json"
test "$(dc volume inspect -f '{{index .Labels "org.yofc.kura.fixture"}}' "$volume")" = "$label"
test "$(dc inspect -f '{{.Id}} {{.Image}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{range .Mounts}}{{.Name}}={{.Destination}}{{end}}' "$old")" = "$old $image $label $volume=$state"
test "$(dc inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{range .Mounts}}{{.Name}} {{.Destination}}{{end}}' "$pg")" = "$label yofc-r201-tls-selector-db /var/lib/postgresql/data"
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
case "$4" in .r201-preserved/*) mkdir -p -m 0700 .r201-preserved ;; esac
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
  test ! -e tls-runtime-active.json || printf '%s\n' tls-runtime-active.json
  find installation-generations tls-generations tls-operations setup-operations server-csr-requests -type f
} | sort | while IFS= read -r f; do
  printf '%s\t%s\t%s\n' "$f" "$(stat -c '%d:%i mode=%a uid=%u' "$f")" "$(sha256sum "$f" | cut -d' ' -f1)"
done
GUEST
}
sample_database() {
    dc exec "$pg" psql -U r201_console -d r201_console -v ON_ERROR_STOP=1 -Atc \
        'select installation_id,setup_operation_id from mgmt_console_installation; select username,tenant_id,role from mgmt_users; select system_identifier from pg_control_system()'
}
stopped() { test "$(dc inspect -f '{{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}}' "$1")" = 'exited 0 false'; }
case "$1" in
old)
    test "$(dc ps -aq --no-trunc --filter "volume=$volume")" = "$old"
    dc exec -u console "$old" cat "$state/$selector" > "$e/original-selector.json"
    jq -e --arg op "$op" '.id==$op' "$e/original-selector.json" >/dev/null
    sample_database > "$e/baseline-db.txt"
    dc stop -s SIGINT -t 30 "$old" >/dev/null
    stopped "$old"
    snapshot > "$e/baseline-stamps.tsv"
    move "$selector" "$saved" > "$e/quarantined-old.tsv"
    dc start "$old" >/dev/null
    rc=0
    node "$r/control/renew.mjs" "$r" rollback > "$p/browser-rollback.log" 2>&1 || rc=$?
    record old-image-fresh-browser-rollback-observed "$rc"
    test "$rc" -eq 0
    dc exec -u console "$old" /usr/local/bin/yofc-management-console installation-maintenance-check > "$e/old-maintenance-check.txt"
    record old-image-package-maintenance-allowed-after-rollback 0
    dc exec -u console "$old" cat "$state/$selector" > "$e/recreated-selector.json"
    jq -e --arg op "$op" '.id!=$op and .tls==null' "$e/recreated-selector.json" >/dev/null
    dc stop -s SIGINT -t 30 "$old" >/dev/null
    stopped "$old"
    snapshot > "$e/old-rollback-stamps.tsv"
    for phase in baseline old-rollback; do
      awk -F '\t' -v selector="$selector" '$1!=selector' "$e/$phase-stamps.tsv" > "$p/$phase-without-selector.tsv"
    done
    cmp "$p/baseline-without-selector.tsv" "$p/old-rollback-without-selector.tsv"
    move "$selector" "$replacement" > "$e/old-replacement-preserved.tsv"
    move "$saved" "$selector" > "$e/old-restored.tsv"
    snapshot > "$e/old-restored-stamps.tsv"
    cmp "$e/baseline-stamps.tsv" "$e/old-restored-stamps.tsv"
    sample_database > "$e/old-restored-db.txt"
    cmp "$e/baseline-db.txt" "$e/old-restored-db.txt"
    record old-reproducer-preserved-original-selector-restored 0
    ;;
prepare-fixed)
    stopped "$old"
    test "$(dc ps -aq --no-trunc --filter "volume=$volume")" = "$old"
    ! dc container inspect yofc-r201-tls-selector-fixed >/dev/null 2>&1
    fixed_image=$(cat "$e/fix-image-id.txt")
    rev=$(cat "$e/fix-revision.txt")
    test "$(dc image inspect -f '{{.Id}} {{.Os}}/{{.Architecture}} {{index .Config.Labels "org.opencontainers.image.revision"}}' "$fixed_image")" = "$fixed_image linux/arm64 $rev"
    dc image inspect -f '{{.Id}} {{.Os}}/{{.Architecture}} {{index .Config.Labels "org.opencontainers.image.revision"}}' "$fixed_image" > "$e/formal-image.tsv"
    dc create --name yofc-r201-tls-selector-fixed --label "org.yofc.kura.fixture=$label" --network yofc-r201-tls-selector-net --memory 512m --restart no \
        --mount "type=volume,source=$volume,target=$state" "$fixed_image" > "$e/fixed-center-id"
    ;;
fixed)
    fixed=$(cat "$e/fixed-center-id")
    fixed_image=$(cat "$e/fix-image-id.txt")
    test "$(dc inspect -f '{{.Id}} {{.Image}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{range .Mounts}}{{.Name}}={{.Destination}}{{end}}' "$fixed")" = "$fixed $fixed_image $label $volume=$state"
    cmp <(printf '%s\n' "$old" "$fixed" | sort) <(dc ps -aq --no-trunc --filter "volume=$volume" | sort)
    stopped "$old"
    origin=$(cat "$e/fixed-origin")
    wait_ready() {
        local attempt
        for attempt in {1..30}; do
            if curl -fsS --max-time 4 --cacert "$p/gateway-issuer.pem" "$origin/health/ready" > "$e/$1-ready.json" 2>/dev/null; then return 0; fi
            sleep 1
        done
        return 1
    }
    dc start "$fixed" >/dev/null
    wait_ready fixed-baseline
    dc exec -u console "$fixed" /usr/local/bin/yofc-management-console installation-maintenance-check > "$e/fixed-baseline-maintenance.txt"
    dc exec "$fixed" sh -ec 'stat -c "binary-owner=%u" /usr/local/bin/yofc-management-console; awk "/^Uid:/{print}" /proc/1/status; sha256sum /usr/local/bin/yofc-management-console; cd /usr/share/kura-management-console/react; sha256sum index.html assets/*' > "$e/fixed-runtime.txt"
    dc inspect -f '{{.Id}} {{.Image}} {{.State.StartedAt}} {{.State.Pid}}' "$fixed" > "$e/fixed-before-process.tsv"
    dc stop -s SIGINT -t 30 "$fixed" >/dev/null
    stopped "$fixed"
    snapshot > "$e/fixed-before-stamps.tsv"
    cmp "$e/baseline-stamps.tsv" "$e/fixed-before-stamps.tsv"
    record fixed-image-on-original-root-before-fault 0
    move "$selector" "$saved" > "$e/quarantined-fixed.tsv"
    dc start "$fixed" >/dev/null
    for attempt in {1..30}; do
        if [[ "$(dc inspect -f '{{.State.Status}}' "$fixed")" == exited ]]; then break; fi
        sleep 1
    done
    dc inspect -f '{{.Id}} {{.State.Status}} {{.State.ExitCode}} {{.State.Pid}} {{.State.OOMKilled}}' "$fixed" > "$e/fixed-fault-state.tsv"
    test "$(cat "$e/fixed-fault-state.tsv")" = "$fixed exited 1 0 false"
    message='active TLS selector missing after activation was recorded; restore the original selector'
    dc logs "$fixed" 2>&1 | grep -F -- "$message" > "$e/fixed-fault-native.log"
    record fixed-formal-image-refuses-selector-loss 1
    rc=0
    curl -fsS --max-time 5 --cacert "$p/gateway-issuer.pem" "$origin/health/live" > "$e/fixed-no-https.log" 2>&1 || rc=$?
    test "$rc" -ne 0
    record fixed-loopback-https-unavailable "$rc"
    rc=0
    dc run --rm --network none --user 999:999 --label "org.yofc.kura.fixture=$label" \
        --mount "type=volume,source=$volume,target=$state,readonly,volume-nocopy" \
        --entrypoint /bin/sh "$fixed_image" -ec \
        'test "$(stat -c %d:%i "$1")" = "$2"; exec /usr/local/bin/yofc-management-console installation-maintenance-check' \
        probe "$state" "$root" > "$e/fixed-fault-maintenance.log" 2>&1 || rc=$?
    test "$rc" -eq 1 && grep -Fq -- "$message" "$e/fixed-fault-maintenance.log"
    record fixed-read-only-maintenance-refuses-selector-loss "$rc"
    snapshot > "$e/fixed-fault-stamps.tsv"
    awk -F '\t' -v selector="$selector" '$1!=selector' "$e/baseline-stamps.tsv" | cmp - "$e/fixed-fault-stamps.tsv"
    sample_database > "$e/fixed-fault-db.txt"
    cmp "$e/baseline-db.txt" "$e/fixed-fault-db.txt"
    record fixed-fault-neither-recreated-selector-nor-other-change 0
    move "$saved" "$selector" > "$e/fixed-restored.tsv"
    dc start "$fixed" >/dev/null
    wait_ready fixed-restored
    cmp "$e/fixed-baseline-ready.json" "$e/fixed-restored-ready.json"
    dc exec -u console "$fixed" /usr/local/bin/yofc-management-console installation-maintenance-check > "$e/fixed-restored-maintenance.txt"
    dc inspect -f '{{.Id}} {{.Image}} {{.State.StartedAt}} {{.State.Pid}}' "$fixed" > "$e/fixed-restored-process.tsv"
    ! cmp -s "$e/fixed-before-process.tsv" "$e/fixed-restored-process.tsv"
    rc=0
    node "$r/control/renew.mjs" "$r" cold fixed > "$p/browser-fixed-cold.log" 2>&1 || rc=$?
    record fixed-same-root-browser-and-tls-peers "$rc"
    test "$rc" -eq 0
    snapshot > "$e/fixed-restored-stamps.tsv"
    cmp "$e/baseline-stamps.tsv" "$e/fixed-restored-stamps.tsv"
    sample_database > "$e/fixed-restored-db.txt"
    cmp "$e/baseline-db.txt" "$e/fixed-restored-db.txt"
    record fixed-original-inode-journal-database-continuity 0
    ;;
*)
    exit 2
    ;;
esac

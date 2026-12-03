#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
id=$(cat "$e/id")
d=(docker --context orbstack)
test "$( "${d[@]}" inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{.HostConfig.NetworkMode}} {{json .Mounts}}' "$id")" = 'r199-dual-history-capacity none []'
root=$(awk '$1=="Root"{print $2}' "$e/scene.log")
test "$( "${d[@]}" exec "$id" stat -c '%d:%i' /)" = "$root"
test "$(awk '$1=="installed-key-service"{print $2}' "$e/exit-codes.tsv")" = 0
test ! -e "$e/backfill-root.jsonl"
"${d[@]}" exec -i "$id" python3 -B - "$root" < "$r/control/anchor.py" > "$e/anchor.json"
"${d[@]}" exec -i "$id" python3 -B - "$root" < "$r/control/full-fixture.py" > "$e/gwt-fixture.json"
printf 'seed-verified-local-only-history-fixture\t0\n' >> "$e/exit-codes.tsv"
rc=0
"${d[@]}" exec -i "$id" python3 -B - fill "$root" < "$r/control/root-history.py" > "$e/backfill-root.jsonl" 2> "$e/backfill-root.stderr" || rc=$?
printf 'real-root-reservations-and-closures\t%s\n' "$rc" >> "$e/exit-codes.tsv"
exit "$rc"

#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
stage=$1
test ! -e "$e/ui-$stage.json"
test -z "$(lsof -t -nP -iTCP:19204 -sTCP:LISTEN || true)"
node "$r/control/cockpit-relay.mjs" > "$e/relay-$stage.log" 2>&1 &
relay=$!
trap 'kill "$relay" 2>/dev/null || true; wait "$relay" 2>/dev/null || true' EXIT
for n in {1..35}; do grep -q 'Cockpit relay on loopback' "$e/relay-$stage.log" && break; kill -0 "$relay"; sleep 0.2; done
grep -q 'Cockpit relay on loopback' "$e/relay-$stage.log"
rc=0
node "$r/control/ui.mjs" "$stage" > "$e/ui-$stage.log" 2>&1 || rc=$?
printf 'ui-%s\t%s\n' "$stage" "$rc" >> "$e/exit-codes.tsv"
cat "$e/ui-$stage.json"
exit "$rc"

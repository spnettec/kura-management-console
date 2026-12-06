#!/bin/bash
# R346: one evidence log and one exit-code row per step.
set -euo pipefail
umask 077
scene=$(cd "$(dirname "$0")/.." && pwd); label=$1; shift
[[ "$label" =~ ^[a-z0-9-]+$ ]]
test ! -e "$scene/evidence/$label.log"
rc=0; "$@" > "$scene/evidence/$label.log" 2>&1 || rc=$?
printf '%s\t%s\n' "$label" "$rc" >> "$scene/evidence/exit-codes.tsv"
if ((rc)); then tail -30 "$scene/evidence/$label.log"; fi
exit "$rc"

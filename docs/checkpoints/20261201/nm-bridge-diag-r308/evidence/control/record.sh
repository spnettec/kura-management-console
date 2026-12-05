#!/bin/bash
# R301: run one host-side command and keep its output as evidence (label, exit code).
set -uo pipefail
umask 077
scene=$(cd "$(dirname "$0")/.." && pwd)
label=$1; shift
[[ "$label" =~ ^[a-z0-9-]+$ ]]
test ! -e "$scene/evidence/$label.log"
date '+%Y-%m-%d %H:%M:%S' > "$scene/evidence/$label.log"
rc=0; "$@" >> "$scene/evidence/$label.log" 2>&1 || rc=$?
printf '%s\t%s\n' "$label" "$rc" >> "$scene/evidence/exit-codes.tsv"
if ((rc)); then tail -30 "$scene/evidence/$label.log"; fi
exit "$rc"

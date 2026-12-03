#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
phase=$1
rc=0
node "$r/control/browser.mjs" "$phase" || rc=$?
printf 'browser-%s\t%s\n' "$phase" "$rc" >> "$r/evidence/exit-codes.tsv"
exit "$rc"

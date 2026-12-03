#!/bin/bash
set -eu
r=$(cd "$(dirname "$0")/.." && pwd)
id=$(cat "$r/evidence/id")
record() {
  local name=$1 code=0; shift
  "$@" > "$r/evidence/$name.log" 2>&1 || code=$?
  printf '%s\t%s\n' "$name" "$code" >> "$r/evidence/exit-codes.tsv"
  if ((code)); then tail -15 "$r/evidence/$name.log"; fi
  return "$code"
}
record stage python3.12 "$r/control/stage.py"
d=(docker --context orbstack)
"${d[@]}" cp "$r/control/vm-install.sh" "$id:/srv/yofc-r206/vm-install.sh"
record install "${d[@]}" exec -i "$id" bash -s < "$r/control/install.sh"

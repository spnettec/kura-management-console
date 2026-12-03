#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
id=$(cat "$e/id")
d=(docker --context orbstack)
test "$( "${d[@]}" inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{.HostConfig.NetworkMode}} {{json .Mounts}}' "$id")" = 'r197b-generation-preflight none []'
test "$(awk '$1=="installed-key-service"{print $2}' "$e/exit-codes.tsv")" = 0
root=$(awk '$1=="Root"{print $2}' "$e/scene.log")
test "$( "${d[@]}" exec "$id" stat -c '%d:%i' /)" = "$root"
"${d[@]}" exec -i "$id" bash -s > "$e/installed-versions.tsv" <<'GUEST'
set -euo pipefail
core=$(dpkg-query -W -f='${Version}' kura-core)
web=$(dpkg-query -W -f='${Version}' kura-management-ui)
dpkg --compare-versions "$core" gt '6.0.0+api2~git20261203024153.5a18871-1'
printf 'core\t%s\ngwt\t%s\n' "$core" "$web"
test -z "$(dpkg --audit)"
GUEST
printf 'debian-version-and-dpkg-audit\t0\n' >> "$e/exit-codes.tsv"
bash "$r/control/run-browser.sh" seed
bash "$r/control/run-browser.sh" refuse
bash "$r/control/snapshot.sh" refusal
first=$(awk '$1==1{print $2}' "$e/preparation-dispatches.tsv")
"${d[@]}" exec -i "$id" python3 -B - "$root" "$first" < "$r/control/cancel-original.py" > "$e/cancel-original.jsonl"
printf 'formal-root-cancellation-original\t0\n' >> "$e/exit-codes.tsv"
bash "$r/control/run-browser.sh" readmit
bash "$r/control/run-browser.sh" archive
bash "$r/control/snapshot.sh" warm
"${d[@]}" exec "$id" systemctl restart kura.service
printf 'restart-same-root-main\t0\n' >> "$e/exit-codes.tsv"
bash "$(dirname "$r")/asset-clone-r187/control/wait-auth.sh" "$id" > "$e/after-restart-auth.txt"
bash "$r/control/run-browser.sh" cold
bash "$r/control/snapshot.sh" cold
jq -en --slurpfile warm "$e/warm-native.json" --slurpfile cold "$e/cold-native.json" '
  ($warm[0].main!=$cold[0].main) and (($warm[0]|del(.main))==($cold[0]|del(.main)))'
printf 'cold-original-and-source-continuity\t0\n' >> "$e/exit-codes.tsv"

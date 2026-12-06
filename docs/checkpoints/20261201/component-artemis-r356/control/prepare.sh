#!/bin/bash
set -euo pipefail
umask 077
b="$PWD/.management-restart-20261201"; r="$b/component-artemis-r356e"
record() { "$r/control/record.sh" "$@"; }
d=(docker --context orbstack)
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
"${d[@]}" cp "$r/artifacts/kura-artemis-r356.deb" "$id:/srv/yofc-r356e/artemis-r356.deb"
printf '%s  /srv/yofc-r356e/artemis-r356.deb\n' "$(cat "$r/evidence/build-kura-artemis-sha256")" > "$r/evidence/successors.sha256"
"${d[@]}" cp "$r/evidence/successors.sha256" "$id:/srv/yofc-r356e/successors.sha256"
"${d[@]}" cp "$r/control/vm-install.sh" "$id:/srv/yofc-r356e/vm-install.sh"
record install "${g[@]}" bash -s < "$r/control/install.sh"
bash "$r/control/components.sh"

#!/bin/bash
set -euo pipefail
umask 077
b="$PWD/.management-restart-20261201"; r="$b/component-install-interrupt-r355"; s="$b/component-upgrade-r354"
record() { "$r/control/record.sh" "$@"; }
d=(docker --context orbstack)
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
: > "$r/evidence/successors.sha256"
for row in kura-management-ui:gwt kura-deployment:deployment kura-wires:wires kura-position:position; do
    pkg=${row%%:*}; role=${row##*:}
    "${d[@]}" cp "$s/artifacts/$pkg-r354.deb" "$id:/srv/yofc-r355/$role-r354.deb"
    printf '%s  /srv/yofc-r355/%s-r354.deb\n' "$(cat "$s/evidence/build-$pkg-sha256")" "$role" >> "$r/evidence/successors.sha256"
done
"${d[@]}" cp "$r/evidence/successors.sha256" "$id:/srv/yofc-r355/successors.sha256"
"${d[@]}" cp "$r/control/vm-install.sh" "$id:/srv/yofc-r355/vm-install.sh"
record install "${g[@]}" bash -s < "$r/control/install.sh"
bash "$r/control/components.sh"

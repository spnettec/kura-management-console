#!/bin/bash
# Install the six sibling packages whose purge interruption was never exercised (debs staged by stage.py).
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); e="$r/evidence"; d=(docker --context orbstack)
id=$(cat "$e/id"); g=("${d[@]}" exec -i "$id")
record() { "$r/control/record.sh" "$@"; }
for f in purge-guest.sh main.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r323/$f"; done
order=(triton yofc-runtime camel opcua cloud container)
for role in "${order[@]}"; do
    digest=$(grep "^$role	" "$r/control/input-pins.tsv" | cut -f2)
    record "$role-staged" "${g[@]}" bash -ec 'cd /srv/yofc-r323; printf "%s  %s.deb\n" "'"$digest"'" "'"$role"'" | sha256sum --status -c -; dpkg-deb -f "'"$role"'.deb" Package Version Architecture; dpkg-deb -I "'"$role"'.deb" depends pre-depends 2>/dev/null || true; for s in preinst prerm postrm; do dpkg-deb --ctrl-tarfile "'"$role"'.deb" | tar -tf - | grep -qx "\./$s" && printf "%s %s lines, lock-mentions %s\n" "$s" "$(dpkg-deb --ctrl-tarfile "'"$role"'.deb" | tar -xOf - "./$s" | wc -l)" "$(dpkg-deb --ctrl-tarfile "'"$role"'.deb" | tar -xOf - "./$s" | grep -c sibling-install-order || true)"; done; true'
done
for role in "${order[@]}"; do
    record "$role-installed" "${g[@]}" bash -ec 'cd /srv/yofc-r323; dpkg -i "'"$role"'.deb"; test -z "$(dpkg --audit)"; dpkg-query -W -f="\${db:Status-Status} \${Version}\n" kura-'"$role"''
done
record registry-installed "${g[@]}" bash -ec 'paste -sd, /opt/eclipse/kura/framework/sibling-install-order; dpkg --audit; echo audit-end'
record snapshots-before "${g[@]}" bash -ec 'cd /srv/yofc-r323; sha256sum /opt/eclipse/kura/user/snapshots/snapshot_*.xml > snapshots-before.sha256; wc -l < snapshots-before.sha256'
record installed-main "${g[@]}" bash /srv/yofc-r323/main.sh

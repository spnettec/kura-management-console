#!/bin/bash
# The base set (vm-install.sh) already contains GWT, Deployment and Wires. Record their maintainer-script facts,
# install the one extra package (Position), then register the starting state.
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); e="$r/evidence"; d=(docker --context orbstack)
id=$(cat "$e/id"); g=("${d[@]}" exec -i "$id")
record() { "$r/control/record.sh" "$@"; }
for f in purge-guest.sh main.sh main-unconfigured.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r353/$f"; done
record base-versions "${g[@]}" bash -ec 'dpkg-query -W -f="\${Package} \${db:Status-Status} \${Version}\n" kura-core kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires; test -z "$(dpkg --audit)"; printf "Registry="; paste -sd, /opt/eclipse/kura/framework/sibling-install-order'
record maintainer-scripts "${g[@]}" bash -ec 'cd /srv/yofc-r353; for role in gwt deployment wires position; do dpkg-deb -f "$role.deb" Package Version Architecture | paste -sd" "; for s in preinst prerm postrm; do if dpkg-deb --ctrl-tarfile "$role.deb" | tar -tf - | grep -qx "./$s"; then printf "  %s %s lines, lock-mentions %s\n" "$s" "$(dpkg-deb --ctrl-tarfile "$role.deb" | tar -xOf - "./$s" | wc -l)" "$(dpkg-deb --ctrl-tarfile "$role.deb" | tar -xOf - "./$s" | grep -c sibling-install-order || true)"; fi; done; done; true'
digest=$(grep "^position	" "$r/control/input-pins.tsv" | cut -f2)
record position-staged "${g[@]}" bash -ec 'cd /srv/yofc-r353; printf "%s  %s\n" "'"$digest"'" "position.deb" | sha256sum --status -c -; dpkg-deb -f position.deb Package Version Architecture'
record position-installed "${g[@]}" bash -ec 'cd /srv/yofc-r353; dpkg -i position.deb; test -z "$(dpkg --audit)"; dpkg-query -W -f="\${db:Status-Status} \${Version}\n" kura-position'
record registry-installed "${g[@]}" bash -ec 'printf "Registry="; paste -sd, /opt/eclipse/kura/framework/sibling-install-order; dpkg --audit; echo audit-end'
record snapshots-before "${g[@]}" bash -ec 'cd /srv/yofc-r353; sha256sum /opt/eclipse/kura/user/snapshots/snapshot_*.xml > snapshots-before.sha256; wc -l < snapshots-before.sha256'
record installed-main "${g[@]}" bash /srv/yofc-r353/main.sh

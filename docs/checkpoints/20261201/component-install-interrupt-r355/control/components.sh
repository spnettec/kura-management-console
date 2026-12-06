#!/bin/bash
# After the base install: copy the guest scripts, record the package and maintainer-script facts, install Position,
# anchor the Root identity, and stage the four retained successors for the downgrade step.
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); e="$r/evidence"; d=(docker --context orbstack)
id=$(cat "$e/id"); g=("${d[@]}" exec -i "$id")
record() { "$r/control/record.sh" "$@"; }
for f in guest.sh main.sh main-unconfigured.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r355/$f"; done
record base-versions "${g[@]}" bash -ec 'dpkg-query -W -f="\${Package} \${db:Status-Status} \${Version}\n" kura-core kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires; test -z "$(dpkg --audit)"; printf "Registry="; paste -sd, /opt/eclipse/kura/framework/sibling-install-order'
record maintainer-scripts "${g[@]}" bash -ec 'cd /srv/yofc-r355; for role in gwt deployment wires position; do dpkg-deb -f "$role.deb" Package Version Architecture | paste -sd" "; for s in preinst postinst prerm postrm; do if dpkg-deb --ctrl-tarfile "$role.deb" | tar -tf - | grep -qx "./$s"; then printf "  %s %s lines, lock-mentions %s\n" "$s" "$(dpkg-deb --ctrl-tarfile "$role.deb" | tar -xOf - "./$s" | wc -l)" "$(dpkg-deb --ctrl-tarfile "$role.deb" | tar -xOf - "./$s" | grep -c sibling-install-order || true)"; fi; done; done; true'
record addon-install-scripts "${g[@]}" bash -ec 'for f in /opt/eclipse/kura/libexec/addons/*/*install*.sh /opt/eclipse/kura/libexec/addons/*/sibling_registry.sh; do test -f "$f" && printf "%s %s lines, lock-mentions %s, flock-waits %s\n" "$f" "$(wc -l < "$f")" "$(grep -c "sibling-install-order" "$f" || true)" "$(grep -c "flock -x -w" "$f" || true)"; done; true'
digest=$(grep "^position	" "$r/control/input-pins.tsv" | cut -f2)
record position-staged "${g[@]}" bash -ec 'cd /srv/yofc-r355; printf "%s  %s\n" "'"$digest"'" "position.deb" | sha256sum --status -c -; dpkg-deb -f position.deb Package Version Architecture'
record position-installed "${g[@]}" bash -ec 'cd /srv/yofc-r355; dpkg -i position.deb; test -z "$(dpkg --audit)"; dpkg-query -W -f="\${db:Status-Status} \${Version}\n" kura-position'
record successor-staged "${g[@]}" bash -ec 'cd /srv/yofc-r355 && sha256sum --strict --check successors.sha256 && echo "four retained successors staged for the downgrade step"'
record identity-anchor "${g[@]}" bash -ec 'cd /srv/yofc-r355; test ! -e root; test ! -e machine.sha256; stat -c "%d:%i" / > root; sha256sum /etc/machine-id > machine.sha256; cat root; cat machine.sha256'
record registry-installed "${g[@]}" bash -ec 'printf "Registry="; paste -sd, /opt/eclipse/kura/framework/sibling-install-order; dpkg --audit; echo audit-end'
record snapshots-before "${g[@]}" bash -ec 'cd /srv/yofc-r355; sha256sum /opt/eclipse/kura/user/snapshots/snapshot_*.xml > snapshots-before.sha256; wc -l < snapshots-before.sha256'
record installed-main "${g[@]}" bash /srv/yofc-r355/main.sh

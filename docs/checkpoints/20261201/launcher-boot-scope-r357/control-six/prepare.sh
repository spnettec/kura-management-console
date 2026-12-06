#!/bin/bash
set -euo pipefail
umask 077
b="$PWD/.management-restart-20261201"; r="$b/launcher-boot-scope-r357b"
record() { "$r/control/record.sh" "$@"; }
d=(docker --context orbstack)
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | grep -v yofc-launcher-boot-scope-r357b-20261207 | sort > "$r/evidence/before-docker"
orbctl list --running > "$r/evidence/before-orb"; prlctl list -o uuid --no-header > "$r/evidence/before-parallels"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
for f in guest357.sh main.sh main-unconfigured.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r357b/$f"; done
"${d[@]}" cp "$r/control/vm-install.sh" "$id:/srv/yofc-r357b/vm-install.sh"
record install "${g[@]}" bash -s < "$r/control/install.sh"
record setup "${g[@]}" bash -ec 'cd /srv/yofc-r357b; for role in triton yofc-runtime camel opcua cloud container; do dpkg -i "$role.deb" >/dev/null; done; test -z "$(dpkg --audit)"; dpkg-query -W -f="\${Package} \${db:Status-Status} \${Version}\n" kura-core kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires kura-triton kura-yofc-runtime kura-camel kura-opcua kura-cloud kura-container; printf "Registry="; paste -sd, /opt/eclipse/kura/framework/sibling-install-order; echo; test ! -e root; stat -c "%d:%i" / > root; sha256sum /etc/machine-id > machine.sha256; cat root; mkdir -p scope'
record installed-main "${g[@]}" bash /srv/yofc-r357b/main.sh

#!/bin/bash
set -euo pipefail
cd /srv/yofc-r155
test "$(hostname)" = yofc-six-component-release-r155-20261203
test "$(cat root)" = "$(stat -c '%d:%i' /)"
sha256sum --strict -c machine.sha256
# docker cp carried over the host UID. Restore Debian ownership of this fixture's original ID.
test -f /etc/machine-id && test ! -L /etc/machine-id
chown root:root /etc/machine-id
chmod 0444 /etc/machine-id
sha256sum --strict -c machine.sha256
export DEBIAN_FRONTEND=noninteractive
for package in deployment wires-before; do dpkg -i "$package.deb"; done
test -z "$(dpkg --audit)"
dpkg-query -W -f='${Package}\t${Version}\t${db:Status-Status}\n' kura-core kura-management-agent kura-networking kura-management-ui kura-deployment kura-wires

#!/bin/bash
set -euo pipefail
cd /srv/yofc-r296
{ sha256sum /etc/machine-id /srv/yofc-r296/artemis.deb /opt/eclipse/kura/user/snapshots/snapshot_*.xml
  dpkg -L kura-artemis | while read -r f; do test -f "$f" && sha256sum "$f"; done; } 2>/dev/null | sed 's/^/SHA /'
dpkg-query -W -f='${db:Status-Status} ${Version}\n' kura-artemis
test -z "$(dpkg --audit)"

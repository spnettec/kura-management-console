#!/bin/bash
set -euo pipefail
cd /srv/yofc-r152
test "$(hostname)" = yofc-plan-audit-r152-20261203
test "$(stat -c '%d:%i' /)" = "$(cat root)"
export DEBIAN_FRONTEND=noninteractive
for p in core ui; do
 before=$(dpkg-deb -f "$p-before.deb" Version)
 after=$(dpkg-deb -f "$p-after.deb" Version)
 dpkg --compare-versions "$after" gt "$before"
 printf '%s upgrade %s -> %s\n' "$p" "$before" "$after"
done
test "$(dpkg-query -W -f '${db:Status-Abbrev}' kura-core)" = "ii "
dpkg -i ui-after.deb
test -z "$(dpkg --audit)"
dpkg-query -W kura-core kura-management-ui kura-management-agent
sha256sum -c installed-expected.sha256
while IFS= read -r line; do dpkg -S "${line#*  }"; done < installed-expected.sha256
sha256sum -c snapshot.sha256
test "$(stat -c '%d:%i' /)" = "$(cat root)"
systemctl show kura.service -p ActiveState -p SubState -p MainPID

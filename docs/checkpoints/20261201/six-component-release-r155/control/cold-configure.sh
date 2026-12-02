#!/bin/bash
set -euo pipefail
cd /srv/yofc-r155
test "$(hostname)" = yofc-six-component-release-r155-20261203
test "$(cat root)" = "$(stat -c '%d:%i' /)"
test "$(cat old-dbus-invocation)" != "$(systemctl show --value -p InvocationID dbus)"
sha256sum --strict -c machine.sha256
sha256sum --strict -c continuity.sha256
export DEBIAN_FRONTEND=noninteractive
test "$(dpkg-query -W -f='${db:Status-Status}' kura-wires)" = unpacked
dpkg --configure kura-wires
dpkg --triggers-only --pending
test -z "$(dpkg --audit)"
for file in agent core networking gwt deployment wires; do
    pkg=$(dpkg-deb -f "$file.deb" Package)
    test "$(dpkg-query -W -f='${db:Status-Status}' "$pkg")" = installed
    test "$(dpkg-query -W -f='${Version}' "$pkg")" = "$(dpkg-deb -f "$file.deb" Version)"
    dpkg-query -W -f='${Package}\t${Version}\t${db:Status-Status}\n' "$pkg"
done
a=$(systemctl show -p MainPID --value kura-management-agent-v2.service)
test "$a" -gt 1
test "$(stat -c %u "/proc/$a")" = "$(id -u $(systemctl show -p User --value kura-management-agent-v2.service))"
awk '/^(Uid|CapEff|NoNewPrivs):/' "/proc/$a/status"
systemctl is-active NetworkManager.service
sha256sum --strict -c continuity.sha256

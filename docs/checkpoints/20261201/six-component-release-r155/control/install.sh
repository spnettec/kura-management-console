#!/bin/bash
set -euo pipefail
cd /srv/yofc-r155
test "$(hostname)" = yofc-six-component-release-r155-20261203
test "$(dpkg --print-architecture)" = arm64
test ! -e /opt/eclipse/kura
export DEBIAN_FRONTEND=noninteractive
stat -c '%d:%i' / > root
sha256sum /etc/machine-id > machine.sha256
dpkg --compare-versions "$(dpkg-deb -f wires.deb Version)" gt "$(dpkg-deb -f wires-before.deb Version)"
dpkg -i deps-ssh.deb deps-nft.deb
for package in agent core networking gwt deployment wires-before; do
    file="$package.deb"
    name=$(dpkg-deb -f "$file" Package)
    dpkg -i "$file"
    test "$(dpkg-query -W -f='${db:Status-Status}' "$name")" = installed
    test "$(dpkg-query -W -f='${Version}' "$name")" = "$(dpkg-deb -f "$file" Version)"
    dpkg-query -W -f='${Package}\t${Version}\t${db:Status-Status}\n' "$name"
done
test -z "$(dpkg --audit)"

#!/bin/bash
set -eu -o pipefail
export DEBIAN_FRONTEND=noninteractive
cd /srv/yofc-r153
test "$(hostname)" = yofc-release-pair-r153-20261203
test "$(dpkg --print-architecture)" = arm64
test -z "$(dpkg --audit)"
dpkg -i ssh.deb nftables_1.1.3-1_arm64.deb
systemd-run --unit=r153-packages /usr/bin/python3 -m http.server --bind 127.0.0.1 --directory /srv/yofc-r153 18083
FILES=http://127.0.0.1:18083
for try in {1..15}; do curl -fsS "$FILES/predecessor.pair" >/dev/null && break; sleep 1; done
# Execute just the unmodified download/install section, keeping the new gateway unenrolled.
sed -n '/^say "\[2\/5\]/,/^say "      verify native recovery TLS/{/verify native recovery TLS/d;p;}' vm-install.sh > package-stage.sh
test "$(grep -c '^apt-get install\|^    apt-get install' package-stage.sh)" = 1
say() { echo "$*"; }
step_pair() {
    read -r CORE_SHA AGENT_SHA < "$1"
    CORE_URL="$FILES/packages/$CORE_SHA.deb"
    AGENT_URL="$FILES/packages/$AGENT_SHA.deb"
    . ./package-stage.sh
    test -z "$(dpkg --audit)"
}
step_pair predecessor.pair
stat -c '%d:%i' / > original.root
sha256sum /opt/eclipse/kura/user/snapshots/snapshot_0.xml > before.sha256
step_pair successor.pair
test "$(cat original.root)" = "$(stat -c '%d:%i' /)"
sha256sum -c before.sha256
dpkg-query -W kura-core kura-management-agent
systemctl stop r153-packages

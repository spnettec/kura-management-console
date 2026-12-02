#!/bin/bash
set -euo pipefail
cd /srv/yofc-r152
test "$(hostname)" = yofc-plan-audit-r152-20261203
test "$(dpkg --print-architecture)" = arm64
export DEBIAN_FRONTEND=noninteractive
test -z "$(dpkg --audit)"
sha256sum *.deb
dpkg -i ssh.deb nftables_1.1.3-1_arm64.deb
dpkg -i agent.deb observer.deb
dpkg -i core-before.deb
dpkg -i ui-before.deb
test -z "$(dpkg --audit)"
dpkg-query -W kura-core kura-management-ui kura-management-agent
stat -c '%d:%i' / > root
sha256sum /opt/eclipse/kura/user/snapshots/snapshot_0.xml > snapshot.sha256
cat snapshot.sha256

#!/bin/bash
set -euo pipefail
cd /srv/yofc-r153
test "$(hostname)" = yofc-release-pair-r153-20261203
test "$(stat -c '%d:%i' /)" = "$(cat original.root)"
read -r core agent < successor.pair
read -r same old < predecessor.pair
test "$same" = "$core"
digest() {
    local package=$1 payload=$2
    local wanted actual
    wanted=$(dpkg-deb --fsys-tarfile "packages/$package.deb" | tar -xOf - ".$payload" | sha256sum | cut -d' ' -f1)
    actual=$(sha256sum "$payload" | cut -d' ' -f1)
    test "$actual" = "$wanted"
    echo "PAYLOAD $actual $payload"
}
digest "$core" "$(readlink -f /opt/eclipse/kura)/plugins/3s/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar"
digest "$agent" /usr/bin/yofc-management-agent
digest "$agent" /usr/share/kura-management-agent/java/org.eclipse.kura.management.bridge.jar
digest "$agent" /usr/lib/kura-management-agent/runtime_setup.py
systemd-run --unit=r153-wrong-agent /usr/bin/python3 -m http.server --bind 127.0.0.1 --directory /srv/yofc-r153 18083
FILES=http://127.0.0.1:18083
for try in {1..15}; do curl -fsS "$FILES/successor.pair" >/dev/null && break; sleep 1; done
export FILES CORE_SHA="$core" AGENT_SHA="$agent" CORE_URL="$FILES/packages/$core.deb" AGENT_URL="$FILES/packages/$old.deb"
say() { echo "$*"; }
export -f say
rc=0
bash -euo pipefail package-stage.sh > wrong.log 2>&1 || rc=$?
test "$rc" != 0
grep -F 'kura-management-agent.deb: FAILED' wrong.log
! grep -q '\[3/5\] install' wrong.log
printf 'Rejected wrong downloaded Agent before apt: exit %s\n' "$rc"
test -z "$(dpkg --audit)"
sha256sum -c before.sha256
systemctl stop r153-wrong-agent

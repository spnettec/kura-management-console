#!/bin/bash
# Kura alone on the fresh Ubuntu: the release-tag Core and Networking, no Agent, no console.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
cd /srv/yofc-r346
test "$(hostname)" = yofc-clock-r346
test ! -e /opt/eclipse/kura
echo "== identity"; test "$(stat -c '%d:%i' /)" = "$(cat root)"; test "$(sha256sum /etc/machine-id | cut -d ' ' -f1)" = "$(cut -d' ' -f1 machine.sha256)"
. /etc/os-release; echo "$PRETTY_NAME"; uname -r; echo "virt=$(systemd-detect-virt)"
echo "== sha256"; sha256sum --strict -c packages.sha256
echo "== packages"; for p in core networking; do printf '%s: Depends=%s\n' "$p" "$(dpkg-deb -f $p.deb Depends | tr '\n' ' ')"; done
apt-get update -qq
apt-get install -y -qq ./core.deb ./networking.deb > apt.out 2>&1 || { rc=$?; echo "apt rc=$rc"; tail -20 apt.out; exit $rc; }
dpkg-query -W -f='${Package} ${db:Status-Status} ${Version}\n' kura-core kura-networking
dpkg-query -W -f='${Package} ${db:Status-Status} ${Version}\n' kura-management-agent 2>&1 | sed 's/^/NOT-INSTALLED-CHECK /' || true
echo "audit rows: $(dpkg --audit | grep -c . || true)"
systemctl is-enabled kura.service 2>&1; systemctl is-active kura-key-recovery.service 2>&1 || true
systemctl start kura.service
for i in $(seq 1 90); do s=$(curl -k -s -o /dev/null -w '%{http_code}' --max-time 2 https://127.0.0.1/ || true); test "$s" = 302 -o "$s" = 200 && break; sleep 2; done
echo "https=$s"
systemctl show kura.service -p ActiveState -p SubState -p Result -p ExecMainStatus -p MainPID | paste -sd' '
java -version 2>&1 | head -1
systemctl is-active NetworkManager.service
ls /opt/eclipse/kura/user/snapshots | head -3

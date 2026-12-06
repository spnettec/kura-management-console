#!/bin/bash
# Kura alone: the release Core and its four siblings, no Agent, no observer, no management console.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
cd /srv/yofc-r343
test "$(hostname)" = yofc-gw-16
echo "== package relations"; for p in core networking gwt deployment wires agent; do printf '%s: Depends=%s | Pre-Depends=%s\n' "$p" "$(dpkg-deb -f $p.deb Depends 2>/dev/null | tr '\n' ' ')" "$(dpkg-deb -f $p.deb Pre-Depends 2>/dev/null | tr '\n' ' ')"; done; echo "agent references in the five packages: $(for p in core networking gwt deployment wires; do dpkg-deb -f $p.deb Depends Pre-Depends Recommends Suggests 2>/dev/null; done | grep -c management-agent || true)"
echo "== install without the Agent"
if dpkg-query -W -f='${db:Status-Status}' kura-core 2>/dev/null | grep -q installed; then echo "already installed (previous attempt of this step)"; else
apt-get install -y -qq "$PWD/core.deb" "$PWD/networking.deb" "$PWD/gwt.deb" "$PWD/deployment.deb" "$PWD/wires.deb" > standalone-apt.out 2>&1 || { rc=$?; echo "apt rc=$rc"; tail -15 standalone-apt.out; }; fi
dpkg-query -W -f='${Package} ${db:Status-Status} ${Version}\n' kura-core kura-networking kura-management-ui kura-deployment kura-wires
dpkg-query -W -f='${Package} ${db:Status-Status} ${Version}\n' kura-management-agent kura-management-nm-observer 2>&1 | sed 's/^/NOT-INSTALLED-CHECK /' || true
echo "audit rows: $(dpkg --audit | grep -c . || true)"
systemctl is-enabled kura.service kura-key-recovery.service 2>&1 | paste -sd' '
systemctl is-active kura-key-recovery.service
systemctl start kura.service || echo "systemctl start kura rc=$?"
for i in $(seq 1 45); do s=$(curl -k -s -o /dev/null -w '%{http_code}' --max-time 2 https://127.0.0.1/ || true); test "$s" = 302 -o "$s" = 200 && break; sleep 2; done
echo "https=$s"
systemctl show kura.service -p ActiveState -p SubState -p Result -p ExecMainStatus -p MainPID | paste -sd' '
journalctl -b --no-pager -u kura.service | grep -vE "gen_config_ini" | tail -14 | cut -c1-230
ls /opt/eclipse/kura/user/snapshots 2>/dev/null | head -3

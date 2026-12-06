#!/bin/bash
# Guest: recover from the wrong order of the sibling reinstall. kura-deployment's preinst requires the installed
# Main to be inactive; the installer installs every package before Kura is ever started.
set -euo pipefail
umask 077
cd /srv/yofc-r360
export DEBIAN_FRONTEND=noninteractive
echo "--- the refusal, from the recorded apt log:"
grep -h "Deployment Main maintenance\|pre-installation script subprocess returned error" "$PWD/reinstall-siblings.log" | cut -c1-200
systemctl stop kura; test "$(systemctl show -p MainPID --value kura)" = 0
rc=0; dpkg --configure kura-management-ui kura-networking kura-wires > "$PWD/recover-configure.log" 2>&1 || rc=$?
printf 'dpkg-configure-three=%s\n' "$rc"; test "$rc" = 0
rc=0; apt-get install -y -qq "$PWD/deployment.deb" > "$PWD/recover-deployment.log" 2>&1 || rc=$?
tail -6 "$PWD/recover-deployment.log" | cut -c1-200
printf 'apt-install-deployment-with-main-inactive=%s\n' "$rc"; test "$rc" = 0
for p in kura-networking kura-management-ui kura-deployment kura-wires kura-core; do test "$(dpkg-query -W -f='${db:Status-Status}' "$p")" = installed; done
test -z "$(dpkg --audit)"
echo "registry: $(paste -sd, /opt/eclipse/kura/framework/sibling-install-order)"
systemctl start kura
for attempt in $(seq 1 90); do systemctl is-active --quiet kura && break; sleep 2; done
sleep 3
systemctl show -p ActiveState -p MainPID kura | paste -sd' '

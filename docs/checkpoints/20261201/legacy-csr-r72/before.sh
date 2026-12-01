#!/bin/sh
set -eu
umask 077
cd /var/tmp/r72
test "$(hostname)" = yofc-legacy-csr-r72-20261202
old=$(dpkg-deb -f deb-old/*.deb Version)
new=$(dpkg-deb -f deb-new/*.deb Version)
dpkg --compare-versions "$new" gt "$old"
test "$(dpkg-query -W -f='${Version}' kura-management-agent)" = "$old"
systemctl is-active kura-management-agent NetworkManager
for act in csr import; do
 rc=0
 if test "$act" = csr; then kura-agent-setup create-certificate-request --gateway r72-offline-fixture refused.csr > "$act.refusal" 2>&1 || rc=$?
 else kura-agent-setup import-identity --gateway r72-offline-fixture --endpoint https://r72.invalid:8444 --ca no-ca --cert no-cert --key no-key > "$act.refusal" 2>&1 || rc=$?; fi
 test "$rc" != 0; grep -F 'Stop the packaged agent' "$act.refusal"; echo "$act active-guard=$rc"
done
test ! -e refused.csr
systemctl disable --now kura-management-agent
test "$(systemctl show -p MainPID --value kura-management-agent)" = 0
test -z "$(dpkg --audit)"
sha256sum /etc/kura-management-agent/agent.env /var/lib/kura-management-agent/.package-v1 /var/lib/kura-management-agent/remote-management.json > original.sha256
mkdir offline-fixture
python3 -B - <<'PY'
import sys
from pathlib import Path
sys.path.insert(0,'/usr/lib/kura-management-agent')
from setup import Setup
s=Setup(Path('/var/tmp/r72/offline-fixture'))
s.create_certificate_request('r72-offline-fixture',Path('/var/tmp/r72/original.csr'))
PY
sha256sum offline-fixture/var/lib/kura-management-agent/certificate-requests/* > fixture.sha256
cat /proc/sys/kernel/random/boot_id > boot
stat -c '%d:%i' / > original-root
dpkg --unpack deb-new/*.deb
test "$(dpkg-query -W -f='${db:Status-Status}' kura-management-agent)" = unpacked
test "$(systemctl show -p MainPID --value kura-management-agent)" = 0
echo "old=$old new=$new unpacked PID=0"

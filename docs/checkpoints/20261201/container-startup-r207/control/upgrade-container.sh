#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
id=$(cat "$r/evidence/id")
digest=$(python3.12 -c 'import json,sys; print(json.load(open(sys.argv[1]))[0]["sha256"])' "$r/evidence/formal-artifacts.json")
test "$(docker --context orbstack inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'r207-container-startup []'
rc=0
docker --context orbstack exec -i "$id" bash -s -- "$digest" > "$r/evidence/upgrade-container.log" 2>&1 <<'GUEST' || rc=$?
set -euo pipefail
cd /srv/yofc-r207
test "$(stat -c '%d:%i' /)" = 1048696:12970533
systemctl show -p MainPID -p InvocationID kura
systemctl stop kura
test "$(systemctl show --value -p MainPID kura)" = 0
test -z "$(docker ps -aq)"
printf "Main confirmed fully stopped\n"
printf '%s  container-successor.deb\n' "$1" | sha256sum --strict -c -
old=$(dpkg-query -W -f='${Version}' kura-container)
new=$(dpkg-deb -f container-successor.deb Version)
dpkg --compare-versions "$new" gt "$old"
printf 'Debian order %s > %s\n' "$new" "$old"
dpkg -i container-successor.deb
test "$(dpkg-query -W -f='${Version}' kura-container)" = "$new"
test -z "$(dpkg --audit)"
stat -c 'Root %d:%i' /
sha256sum /opt/eclipse/kura/user/snapshots/snapshot_*.xml
test ! -e /opt/eclipse/kura/plugins/6s/r206-probe.jar
test "$(sha256sum /etc/machine-id | cut -d ' ' -f1)" = 33ccbf078385e7489ecaede8366cbc1e2dbb55799395c60f6b90b680953a9959
systemctl start kura
systemctl show -p MainPID -p InvocationID -p ActiveState kura
GUEST
printf 'formal-container-upgrade\t%s\n' "$rc" >> "$r/evidence/exit-codes.tsv"
cat "$r/evidence/upgrade-container.log"
exit "$rc"

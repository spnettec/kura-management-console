#!/bin/bash
set -euo pipefail
umask 077
cd /srv/yofc-r124
bash r127/retained-identities.sh "$1" "$2"
test -z "$(dpkg --audit)"
test "$(cat r126/operation.id)" = e5bd3647-e566-4608-b355-007e09531726
id=$(cat r126/operation.id)
admin=/var/lib/kura-management-agent-admin
test ! -e "$admin/.source-update-pending.json"
test ! -e "$admin/source-pairs/$id"
cd r127
chmod 600 agent.deb observer.deb
test "$(stat -c '%u:%g:%a:%h' agent.deb)" = 0:0:600:1
sha256sum --strict -c packages.sha256
version=$(dpkg-deb -f agent.deb Version)
test "$(dpkg-deb -f observer.deb Version)" = "$version"
for package in kura-management-agent kura-management-nm-observer; do
    original=$(dpkg-query -W -f '${Version}' "$package")
    test "$original" = 0.1.0~r123.1.94aeae8-1
    dpkg --compare-versions "$version" gt "$original"
done
install -d -m700 controller
for src in runtime_setup.py setup.py; do
    dpkg-deb --fsys-tarfile agent.deb | tar -xOf - "./usr/lib/kura-management-agent/$src" >"controller/$src"
done
(cd controller && sha256sum --strict -c ../controller.sha256)
for wait in $(seq 1 30); do
    state=$(systemctl show -P ActiveState kura.service)
    if test "$state" = active || test "$state" = failed; then break; fi
    sleep 1
 done
systemctl show kura.service kura-management-agent-v2.service -p Id -p MainPID -p ControlPID -p ActiveState -p Result
systemctl stop kura.service kura-management-agent-v2.service
systemctl stop kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket
for service in kura.service kura-management-agent-v2.service; do
    test "$(systemctl show -P MainPID "$service")" = 0
    test "$(systemctl show -P ControlPID "$service")" = 0
    case "$(systemctl show -P ActiveState "$service")" in inactive|failed) ;; *) exit 38;; esac
 done
initialization=$(cat ../initialization.id)
sha=$(sha256sum agent.deb | awk '{print $1}')
printf 'Original initialization %s, original maintenance request %s, verified incoming %s\n' "$initialization" "$id" "$version"
/usr/bin/python3 -I "$PWD/controller/runtime_setup.py" prepare-local-kura-source-update \
    --initialization-id "$initialization" --request-id "$id" --package "$PWD/agent.deb" --sha256 "$sha" >prepare.raw
python3 -B -c 'import json,sys; v=json.load(open("prepare.raw")); print(v); assert v["state"]=="UNKNOWN" and v["requestId"]==sys.argv[1]' "$id"
test -s "$admin/.source-update-pending.json"
DEBIAN_FRONTEND=noninteractive dpkg -i ./agent.deb ./observer.deb
test -z "$(dpkg --audit)"
/usr/sbin/kura-agent-setup source-update-status --initialization-id "$initialization" --request-id "$id" >after.raw
python3 -B -c 'import json,sys; v=json.load(open("after.raw")); print({k:v[k] for k in ("state","requestId","unitStarted") if k in v}); assert v["state"]=="APPLIED" and v["unitStarted"] is False and v["requestId"]==sys.argv[1]' "$id"
for package in kura-management-agent kura-management-nm-observer; do
    test "$(dpkg-query -W -f '${Version}' "$package")" = "$version"
done
test -z "$(dpkg --verify kura-management-agent kura-management-nm-observer)"
systemctl enable kura-management-agent-v2.service kura-management-nm-firewall-boot.service kura-management-nm-writer.socket kura-management-nm-observer.socket
systemctl is-enabled kura.service kura-management-agent-v2.service kura-management-nm-firewall-boot.service kura-management-nm-writer.socket kura-management-nm-observer.socket
sha256sum /usr/bin/yofc-management-agent
cd ..
bash r127/retained-identities.sh "$1" "$2"

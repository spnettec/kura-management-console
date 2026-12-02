#!/bin/bash
set -euo pipefail
umask 077
cd /srv/yofc-r128
bash r129/r129-identity.sh "$1" "$2"
cd r129
sha256sum --strict -c packages.sha256
test "$(stat -c '%u:%g:%a:%h' agent.deb)" = 0:0:600:1
version=$(dpkg-deb -f agent.deb Version)
test "$(dpkg-deb -f observer.deb Version)" = "$version"
test "$version" = "$3"
for package in kura-management-agent kura-management-nm-observer; do
    original=$(dpkg-query -W -f '${Version}' "$package")
    test "$original" = 0.1.0~r127.1.72692b2-1
    dpkg --compare-versions "$version" gt "$original"
done
initialization=$(cat ../initialization.id)
id=$(cat /proc/sys/kernel/random/uuid)
test ! -e maintenance.id
printf '%s\n' "$id" >maintenance.id
admin=/var/lib/kura-management-agent-admin
test ! -e "$admin/.source-update-pending.json"
test ! -e "$admin/source-pairs/$id"
systemctl stop kura.service kura-management-agent-v2.service
systemctl stop kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket
for service in kura.service kura-management-agent-v2.service; do
    test "$(systemctl show -P MainPID "$service")" = 0
    test "$(systemctl show -P ControlPID "$service")" = 0
    case "$(systemctl show -P ActiveState "$service")" in inactive|failed) ;; *) exit 38;; esac
done
elfBefore=$(sha256sum /usr/bin/yofc-management-agent | cut -d' ' -f1)
printf 'Initialization %s maintenance %s version %s ELF before %s\n' "$initialization" "$id" "$version" "$elfBefore"
sha=$(sha256sum agent.deb | awk '{print $1}')
/usr/sbin/kura-agent-setup prepare-local-kura-source-update --initialization-id "$initialization" --request-id "$id" \
   --package "$PWD/agent.deb" --sha256 "$sha" >prepare.raw
python3 -B - "$id" <<'PY'
import json,sys
v=json.load(open('prepare.raw'))
assert v['state']=='UNKNOWN' and v['requestId']==sys.argv[1]
print('Source update prepared', v['requestId'],v['state'])
PY
test -f "$admin/.source-update-pending.json"
DEBIAN_FRONTEND=noninteractive dpkg -i ./agent.deb ./observer.deb
test -z "$(dpkg --audit)"
/usr/sbin/kura-agent-setup source-update-status --initialization-id "$initialization" --request-id "$id" >after.raw
python3 -B - "$id" <<'PY'
import json,sys
v=json.load(open('after.raw'))
assert v['state']=='APPLIED' and v['unitStarted'] is False and v['requestId']==sys.argv[1]
print('Source update outcome', v['requestId'],v['state'],'unitStarted',v['unitStarted'])
PY
for package in kura-management-agent kura-management-nm-observer; do
    test "$(dpkg-query -W -f '${Version}' "$package")" = "$version"
done
systemctl enable kura-management-agent-v2.service kura-management-nm-firewall-boot.service kura-management-nm-writer.socket kura-management-nm-observer.socket
systemctl is-enabled kura.service kura-management-agent-v2.service kura-management-nm-firewall-boot.service kura-management-nm-writer.socket kura-management-nm-observer.socket
sha256sum /usr/bin/yofc-management-agent
bash r129-identity.sh "$1" "$2"

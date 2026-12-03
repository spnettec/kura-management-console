#!/bin/bash
set -euo pipefail
umask 077
cd /srv/yofc-r229/r231/continuation
base=../..
admin=/var/lib/kura-management-agent-admin
[[ $(hostname) == yofc-nm-handback-publication-r229-20261204 ]]
[[ $(stat -c %d:%i /) == $(cat "$base/root") ]]
[[ $(stat -c %d:%i /var/lib/kura-management-nm-writer) == 1048610:13089544 ]]
cmp "$base/boot.id" /proc/sys/kernel/random/boot_id
sha256sum --strict -c packages.sha256
sha256sum --strict -c retained-before.sha256
version=$(dpkg-deb -f agent.deb Version)
[[ $version == "$(dpkg-deb -f observer.deb Version)" ]]
for package in kura-management-agent kura-management-nm-observer; do
    old=$(dpkg-query -W -f '${Version}' "$package")
    [[ $old == 0.1.0~r231.bebea89-1 ]]
    dpkg --compare-versions "$version" gt "$old"
done
[[ $(systemctl show -P MainPID kura.service) == 0 ]]
test ! -e "$admin/.source-update-pending.json"
if [[ ! -e maintenance.id ]]; then cat /proc/sys/kernel/random/uuid > maintenance.id; fi
id=$(cat maintenance.id)
[[ "$id" =~ ^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$ ]]
test ! -e "$admin/source-pairs/$id"
for artifact in agent.deb observer.deb; do
    [[ $(stat -c %u:%g:%a:%h "$artifact") == 0:0:600:1 ]]
done
initialization=$(cat "$base/initialization.id")
sha=$(sha256sum agent.deb | cut -d ' ' -f 1)
systemctl stop kura-management-agent-v2.service kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket
printf 'Original initialization %s, maintenance %s, approved version %s\n' "$initialization" "$id" "$version"
/usr/sbin/kura-agent-setup prepare-material-kura-source-update --initialization-id "$initialization" --request-id "$id" \
    --package "$PWD/agent.deb" --sha256 "$sha" > prepare-update.json
python3 -B -c 'import json; from pathlib import Path; r=json.loads(Path("prepare-update.json").read_text()); assert r["state"]=="UNKNOWN" and r["requestId"]==Path("maintenance.id").read_text().strip(); print("Maintenance prepared", r["requestId"])'
DEBIAN_FRONTEND=noninteractive dpkg -i ./agent.deb ./observer.deb
[[ -z $(dpkg --audit) ]]
/usr/sbin/kura-agent-setup source-update-status --initialization-id "$initialization" --request-id "$id" > update-status.json
python3 -B -c 'import json; from pathlib import Path; r=json.loads(Path("update-status.json").read_text()); assert r["state"]=="APPLIED" and r["requestId"]==Path("maintenance.id").read_text().strip() and r["unitStarted"] is False; print("Maintenance",r["state"], "unitStarted",r["unitStarted"])'
for package in kura-management-agent kura-management-nm-observer; do
    [[ $version == "$(dpkg-query -W -f '${Version}' "$package")" ]]
done
systemctl start kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket kura-management-agent-v2.service
systemctl is-active kura-management-agent-v2.service NetworkManager.service named.service kura-dhcp.service
[[ $(systemctl show -P MainPID kura.service) == 0 ]]
cmp "$base/boot.id" /proc/sys/kernel/random/boot_id
sha256sum --strict -c retained-before.sha256
sha256sum /usr/bin/yofc-management-agent

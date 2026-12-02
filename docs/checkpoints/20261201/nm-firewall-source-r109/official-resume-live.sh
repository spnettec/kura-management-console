#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-firewall-source-r109-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = 3b860ffd-b7df-4f7a-9806-7181ea67d3cb
cd /srv/yofc-r109/r109
root=/var/lib/kura-management-nm-writer
root_identity="$(stat -c '%d:%i' "$root")"
test "$root_identity" = 2050:2884735
test ! -e "$root/nm-template" && test ! -e "$root/nm-ownership"
test "$(systemctl show -P MainPID kura.service)" = 0
test "$(systemctl show -P MainPID kura-management-agent-v2.service)" = 0
main=35298
agent=24553
nm=2011
test "$(systemctl show -P MainPID NetworkManager.service)" = "$nm"
profile="$(nmcli -g connection.uuid connection show r109-paired-source)"
test "$profile" = 65020c43-8703-4b3d-a65e-12503d842af6
test "$(dpkg-query -W -f '${db:Status-Status} ${Version}' kura-management-agent)" = 'installed 0.1.0~r108.1.65585bf-1'
test "$(dpkg-query -W -f '${db:Status-Status} ${Version}' kura-management-nm-observer)" = 'unpacked 0.1.0~r109.1.dde360a-1'
id="$(cat maintenance.id)"
init="$(cat ../initialization.id)"
test "$id" = e6b6cf22-346a-4dff-919c-027cde2f9a5f
test ! -e /var/lib/kura-management-agent-admin/.source-update-pending.json
test ! -e "/var/lib/kura-management-agent-admin/source-pairs/$id"
(test ! -s maintenance-prepare.raw && mv -- maintenance-prepare.raw maintenance-prepare-before-file-fix.raw)
stat -c 'Before private package metadata %a %u:%g %h' next-agent.deb
chown root:root -- next-agent.deb next-observer.deb
chmod 600 -- next-agent.deb next-observer.deb
stat -c 'After private package metadata %a %u:%g %h' next-agent.deb
sha256sum --strict -c packages.sha256
expected="$(awk '$2=="next-agent.deb"{print $1}' packages.sha256)"
printf 'Original maintenance operation %s had no published intent before correcting the local staging file\n' "$id"
kura-agent-setup prepare-local-kura-source-update --request-id "$id" --initialization-id "$init" --package "$PWD/next-agent.deb" --sha256 "$expected" >maintenance-prepare.raw
kura-agent-setup source-update-status --request-id "$id" --initialization-id "$init" >maintenance-before.raw
dpkg --unpack ./next-agent.deb
dpkg --configure kura-management-agent kura-management-nm-observer
kura-agent-setup complete-source-update --request-id "$id" --initialization-id "$init" >maintenance-complete.raw
kura-agent-setup source-update-status --request-id "$id" --initialization-id "$init" >maintenance-after.raw
python3 - <<'PY'
from pathlib import Path
import json
for n in ("prepare","before","complete","after"):
    value=json.loads(Path("maintenance-"+n+".raw").read_text())
    print(n, {k:value[k] for k in ("state","requestId","initializationId") if k in value})
    if n=="after":
        assert value["state"]=="APPLIED"
PY
test -z "$(dpkg --audit)"
test -z "$(dpkg --verify kura-management-agent kura-management-nm-observer)"
test "$(systemctl show -P MainPID kura.service)" = 0
test "$(systemctl show -P MainPID kura-management-agent-v2.service)" = 0
test "$(stat -c '%d:%i' "$root")" = "$root_identity"
systemctl start kura-management-agent-v2.service kura.service
systemctl start kura-management-nm-writer.socket kura-management-nm-observer.socket
python3 -B ../current-probe.py
systemctl is-active kura.service kura-management-agent-v2.service kura-management-nm-writer.socket kura-management-nm-observer.socket
new_main="$(systemctl show -P MainPID kura.service)"
new_agent="$(systemctl show -P MainPID kura-management-agent-v2.service)"
test "$new_main" -gt 1 && test "$main" != "$new_main"
test "$new_agent" -gt 1 && test "$agent" != "$new_agent"
test "$(systemctl show -P MainPID NetworkManager.service)" = "$nm"
test "$(readlink /proc/"$new_main"/fd/9)" = /run/kura-key-service/writers/lease.lock
test "$(nmcli -g connection.uuid connection show r109-paired-source)" = "$profile"
test "$(nmcli -g GENERAL.CONNECTION device show "$(cat ../secondary)")" = r109-paired-source
ip -j route show dev "$(cat ../primary)" | cmp - ../evidence/primary-pre-config.json
cmp /usr/bin/yofc-management-agent "/proc/$new_agent/exe"
printf 'After Root %s Main %s Agent %s NetworkManager %s profile %s\n' "$root_identity" "$new_main" "$new_agent" "$nm" "$profile"
systemctl cat kura-management-nm-writer@.service | grep -E '^(BindReadOnlyPaths=.*ip_forward:|ProcSubset=|NoNewPrivileges=|CapabilityBoundingSet=|ProtectKernelTunables=)'
dpkg-query -W kura-management-agent kura-management-nm-observer kura-core kura-networking network-manager openjdk-21-jre-headless
awk '/^Uid:|^NoNewPrivs:|^CapEff:|^CapBnd:/' "/proc/$new_agent/status"
sha256sum /usr/bin/yofc-management-agent "/proc/$new_agent/exe" /usr/lib/systemd/system/kura-management-nm-writer@.service

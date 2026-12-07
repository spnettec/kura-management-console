#!/bin/bash
# R365 guest: the state after the kill (phase "killed") and after the cold boot (phase "cold").
set -euo pipefail
cd /srv/yofc-r365
phase=$1
FENCE=/var/lib/kura-key-service/maintenance.json
KURA=/opt/eclipse/kura
bus() { busctl --json=short call org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus GetId; }
echo "package: $(dpkg-query -W -f='kura-core ${db:Status-Abbrev} ${db:Status-Status} ${Version}' kura-core 2>&1)"
echo "agent package: $(dpkg-query -W -f='kura-management-agent ${db:Status-Status}' kura-management-agent)"
echo "--- dpkg --audit:"; dpkg --audit 2>&1 | cut -c1-200
if test -e "$FENCE"; then python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print("fence:", {k: d.get(k) for k in ("id", "state", "firstAction")})' "$FENCE"; else echo "fence: absent"; fi
echo "key-service directory: $(ls -A /var/lib/kura-key-service 2>/dev/null | paste -sd,)"
echo "package-history: $(ls -A /var/lib/kura-key-service/package-history 2>/dev/null | paste -sd, || true)"
echo "/opt/eclipse: $(ls -A /opt/eclipse 2>/dev/null | paste -sd,)"
echo "/opt/eclipse/kura: $(readlink "$KURA" 2>/dev/null || echo absent); entries: $(ls -A "$KURA" 2>/dev/null | paste -sd,)"
echo "kura.service: unit-file=$(systemctl show -p UnitFileState --value kura.service 2>/dev/null) load=$(systemctl show -p LoadState --value kura.service) active=$(systemctl show -p ActiveState --value kura.service) mainpid=$(systemctl show -p MainPID --value kura.service) nrestarts=$(systemctl show -p NRestarts --value kura.service)"
echo "unit assertion lines: $(grep -hE '^Assert' /lib/systemd/system/kura.service 2>/dev/null | paste -sd';')"
echo "kura units: $(systemctl list-units --all --no-legend 'kura*' 'r365*' 2>/dev/null | awk '{print $1 ":" $3 ":" $4}' | paste -sd' ')"
echo "kura unit files: $(systemctl list-unit-files --no-legend 'kura*' 2>/dev/null | awk '{print $1 ":" $2}' | paste -sd' ')"
if systemctl is-active --quiet kura-key-recovery 2>/dev/null; then echo "Recovery HTTPS $(curl -fsS --cacert /etc/kura/recovery-tls/server.crt https://localhost:9443/ -o /dev/null -w '%{http_code}' || true)"; else echo "kura-key-recovery: $(systemctl is-active kura-key-recovery 2>&1)"; fi
echo "agent service: $(systemctl show -p UnitFileState -p ActiveState -p MainPID kura-management-agent-v2 | paste -sd' ')"
test ! -e /var/lib/kura-management-agent-admin/initialization.json && echo "agent: not initialized yet (the installer initializes it after Core)"
echo "encryption key: $(sha256sum /etc/kura/credentials/kura_encryption_key 2>/dev/null | cut -c1-16 || echo absent)"
bus > "$PWD/dbus.$phase"
if test "$phase" = cold; then
    if cmp -s "$PWD/dbus.killed" "$PWD/dbus.cold"; then echo "D-Bus id unchanged: no cold boot" >&2; exit 3; fi
    echo "D-Bus id changed across the cold boot"
    echo "AssertResult=$(systemctl show -p AssertResult --value kura.service)"
    test "$(systemctl show -p MainPID --value kura.service)" = 0
fi

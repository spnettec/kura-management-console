#!/bin/bash
# R360 guest. Core remove -> cold boot -> purge -> cold boot -> reinstall, following the package's own scripts.
set -euo pipefail
umask 077
cd /srv/yofc-r360
test "$(hostname)" = yofc-core-purge-r360-20261207
export DEBIAN_FRONTEND=noninteractive
RETAINED=/var/lib/kura-retained
FENCE=/var/lib/kura-key-service/maintenance.json
KEY=/etc/kura/credentials/kura_encryption_key
phase=$1

bus() { busctl --json=short call org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus GetId; }
packages() { dpkg-query -W -f="\${Package} \${db:Status-Status} \${Version}\n" kura-core kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires 2>&1; }
agent() {
    systemctl is-active kura-management-agent-v2 NetworkManager | paste -sd' '
    local id
    id=$(python3 -c 'import json; print(json.load(open("/var/lib/kura-management-agent-admin/initialization.json"))["operationId"])')
    python3 /usr/lib/kura-management-agent/runtime_setup.py status --request-id "$id" > "$PWD/agent-status-$phase.json" || true
    python3 - "$PWD/agent-status-$phase.json" <<'PYX'
import json, sys
try:
    d = json.load(open(sys.argv[1]))
    print('Agent status:', {k: d.get(k) for k in ('state', 'currentReadiness', 'canControl', 'kuraAvailable') if k in d})
except Exception as e:
    print('Agent status unreadable:', e)
PYX
}
fence() { if test -e "$FENCE"; then python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print("fence:", {k: d.get(k) for k in ("id", "state", "firstAction")})' "$FENCE"; else echo "fence: absent"; fi; }
retained() {
    if test -d "$RETAINED"; then
        echo "retained: present; entries: $(ls -A "$RETAINED" | paste -sd,)"
        python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print("retained record:", {k: d.get(k) for k in ("schema", "purpose", "operation", "name", "holder") if k in d})' "$RETAINED/removal-home.json" 2>/dev/null || echo "retained record: unreadable"
        echo "retained trees: $(du -sh "$RETAINED" 2>/dev/null | cut -f1); snapshots in retained: $(ls "$RETAINED"/user/snapshots 2>/dev/null | paste -sd,)"
    else
        echo "retained: absent"
    fi
}
eclipse() { echo "/opt/eclipse: $(ls -A /opt/eclipse 2>/dev/null | paste -sd,)"; }
kura_unit() { echo "kura.service: unit-file=$(systemctl show -p UnitFileState --value kura.service 2>/dev/null) load=$(systemctl show -p LoadState --value kura.service) active=$(systemctl show -p ActiveState --value kura.service) mainpid=$(systemctl show -p MainPID --value kura.service)"; }
key() { if test -e "$KEY"; then echo "encryption key: $(sha256sum "$KEY" | cut -c1-16)…"; else echo "encryption key: absent"; fi; }
snapshots() { echo "snapshots: $(ls /opt/eclipse/kura/user/snapshots 2>/dev/null | paste -sd,)"; }

case "$phase" in
baseline)
    test "$(stat -c '%i' /)" = "$(cut -d: -f2 root)"
    echo "Root $(cat root)"
    test ! -e "$RETAINED"; test ! -e "$FENCE"
    packages; kura_unit; key; snapshots; retained; fence; eclipse
    sha256sum "$KEY" /opt/eclipse/kura/user/snapshots/snapshot_*.xml > "$PWD/baseline-hashes"
    bus > "$PWD/dbus.baseline"
    agent
    ;;
remove-dependencies)
    rc=0; dpkg --remove kura-networking kura-management-ui kura-deployment kura-wires > "$PWD/remove-dependencies.dpkg" 2>&1 || rc=$?
    tail -12 "$PWD/remove-dependencies.dpkg"; printf 'dpkg-remove-dependencies=%s\n' "$rc"; test "$rc" = 0
    test -z "$(dpkg --audit)"
    for p in kura-networking kura-management-ui kura-deployment kura-wires; do test "$(dpkg-query -W -f='${db:Status-Status}' "$p")" = config-files; done
    echo "registry after the dependency removal: $(paste -sd, /opt/eclipse/kura/framework/sibling-install-order 2>/dev/null || echo none)"
    packages
    ;;
remove-core)
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = installed
    rc=0; dpkg --remove kura-core > "$PWD/remove-core.dpkg" 2>&1 || rc=$?
    grep -vE "^\(Reading database|^Preparing|^Removing kura-core" "$PWD/remove-core.dpkg" | tail -30 | cut -c1-200
    printf 'dpkg-remove-core=%s\n' "$rc"; test "$rc" = 0
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = config-files
    test -z "$(dpkg --audit)"
    test -d "$RETAINED"; test -e "$FENCE"
    test ! -e /opt/eclipse/kura; test ! -e /lib/systemd/system/kura.service
    test "$(ss -ltn '( sport = :443 )' | grep -c :443 || true)" = 0
    packages; kura_unit; key; retained; fence; eclipse
    agent
    ;;
cold-removed)
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = config-files
    test -d "$RETAINED"; test -e "$FENCE"; test ! -e /opt/eclipse/kura
    bus > "$PWD/dbus.cold-removed"
    if cmp -s "$PWD/dbus.baseline" "$PWD/dbus.cold-removed"; then echo "D-Bus id unchanged: no cold boot" >&2; exit 3; fi
    echo "D-Bus id changed across the cold boot"
    echo "Root $(cat root) (inode must match)"; test "$(stat -c '%i' /)" = "$(cut -d: -f2 root)"
    packages; kura_unit; key; retained; fence; eclipse
    sha256sum -c "$PWD/baseline-hashes" 2>&1 | sed 's#^#baseline file: #' || true
    agent
    ;;
purge-core)
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = config-files
    rc=0; dpkg --purge kura-core > "$PWD/purge-core.dpkg" 2>&1 || rc=$?
    grep -vE "^\(Reading database" "$PWD/purge-core.dpkg" | tail -16 | cut -c1-200
    printf 'dpkg-purge-core=%s\n' "$rc"; test "$rc" = 0
    ! dpkg-query -W kura-core 2>/dev/null
    test -z "$(dpkg --audit)"
    test ! -e "$RETAINED"
    test -e "$KEY"
    cmp <(sha256sum "$KEY" | cut -d' ' -f1) <(grep "$KEY" "$PWD/baseline-hashes" | cut -d' ' -f1) && echo "the encryption key is byte-identical to the baseline"
    packages; kura_unit; key; retained; fence; eclipse
    echo "snapshot files anywhere under /var/lib or /opt: $(find /var/lib /opt -name 'snapshot_*.xml' 2>/dev/null | paste -sd, || true)"
    agent
    ;;
cold-purged)
    ! dpkg-query -W kura-core 2>/dev/null
    test ! -e "$RETAINED"; test -e "$KEY"
    bus > "$PWD/dbus.cold-purged"
    if cmp -s "$PWD/dbus.cold-removed" "$PWD/dbus.cold-purged"; then echo "D-Bus id unchanged: no cold boot" >&2; exit 3; fi
    echo "D-Bus id changed across the second cold boot"
    test "$(stat -c '%i' /)" = "$(cut -d: -f2 root)"
    packages; kura_unit; key; retained; fence; eclipse
    agent
    ;;
reinstall-core)
    ! dpkg-query -W kura-core 2>/dev/null
    rc=0; apt-get install -y -qq "$PWD/core.deb" > "$PWD/reinstall-core.log" 2>&1 || rc=$?
    tail -24 "$PWD/reinstall-core.log" | cut -c1-200
    printf 'apt-install-core=%s\n' "$rc"; test "$rc" = 0
    test "$(dpkg-query -W -f='${db:Status-Status} ${Version}' kura-core)" = "installed $(dpkg-deb -f "$PWD/core.deb" Version)"
    test -z "$(dpkg --audit)"
    test ! -e "$FENCE"
    test -e /lib/systemd/system/kura.service
    cmp <(sha256sum "$KEY" | cut -d' ' -f1) <(grep "$KEY" "$PWD/baseline-hashes" | cut -d' ' -f1) && echo "the encryption key is still byte-identical to the baseline"
    packages; kura_unit; key; retained; fence; eclipse; snapshots
    systemctl start kura
    for attempt in $(seq 1 90); do systemctl is-active --quiet kura && break; sleep 2; done
    sleep 3
    ;;
reinstall-siblings)
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = installed
    rc=0; apt-get install -y -qq "$PWD/networking.deb" "$PWD/gwt.deb" "$PWD/deployment.deb" "$PWD/wires.deb" > "$PWD/reinstall-siblings.log" 2>&1 || rc=$?
    tail -12 "$PWD/reinstall-siblings.log" | cut -c1-200
    printf 'apt-install-siblings=%s\n' "$rc"; test "$rc" = 0
    for p in kura-networking kura-management-ui kura-deployment kura-wires; do test "$(dpkg-query -W -f='${db:Status-Status}' "$p")" = installed; done
    test -z "$(dpkg --audit)"
    echo "registry: $(paste -sd, /opt/eclipse/kura/framework/sibling-install-order)"
    systemctl restart kura
    for attempt in $(seq 1 90); do systemctl is-active --quiet kura && break; sleep 2; done
    sleep 3
    ;;
identity)
    # Does the reinstalled Kura still know the administrator, or does purging reset the console identity?
    for attempt in $(seq 1 45); do openssl s_client -connect 127.0.0.1:443 -showcerts </dev/null 2>/dev/null | openssl x509 -out "$PWD/https.pem" 2>/dev/null && break; sleep 2; done
    pin="$(openssl x509 -in "$PWD/https.pem" -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | base64 | tr -d '\n')"
    status="$(curl --silent --show-error --max-time 30 --insecure --pinnedpubkey "sha256//$pin" -o "$PWD/login-admin-admin.json" -w '%{http_code}' -H 'Content-Type: application/json' --data-binary '{"username":"admin","password":"admin"}' https://127.0.0.1/services/session/v1/login/password)" || true
    echo "login admin/admin after the purge and reinstall: HTTP $status; $(cut -c1-160 "$PWD/login-admin-admin.json")"
    echo "HTTPS certificate before: $(sha256sum "$PWD/https.pem" | cut -c1-16)…"
    ;;
agent-after)
    agent
    echo "enrollment sockets: $(systemctl is-active kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket | paste -sd' ')"
    echo "key service: $(systemctl is-active kura-key-service.socket kura-key-recovery.service 2>&1 | paste -sd' ')"
    ;;
reauthorize)
    # The same three authorization steps the installer runs after Core is installed.
    systemctl stop kura kura-management-agent-v2 2>/dev/null || true
    python3 /usr/lib/kura-management-agent/runtime_setup.py authorize-kura-peer --request-id "$(python3 -c 'import uuid; print(uuid.uuid4())')" 2>&1 | tail -3 | cut -c1-200
    python3 /usr/lib/kura-management-agent/runtime_setup.py authorize-enrollment-reader --request-id "$(python3 -c 'import uuid; print(uuid.uuid4())')" 2>&1 | tail -3 | cut -c1-200
    systemctl enable --now kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket 2>&1 | tail -2
    systemctl start kura-management-agent-v2 kura
    sleep 5
    agent
    ;;
esac

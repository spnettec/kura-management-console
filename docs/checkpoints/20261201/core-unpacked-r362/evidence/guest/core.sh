#!/bin/bash
# R362 guest. Core dpkg --unpack over the installed release Core (an in-place upgrade stopped after
# the unpack), one cold boot in that state, then dpkg --configure. Seeded user data is read back after.
set -euo pipefail
umask 077
cd /srv/yofc-r362
test "$(hostname)" = yofc-core-unpacked-r362-20261207
export DEBIAN_FRONTEND=noninteractive
RETAINED=/var/lib/kura-retained
FENCE=/var/lib/kura-key-service/maintenance.json
KEY=/etc/kura/credentials/kura_encryption_key
KURA=/opt/eclipse/kura
MARKER=data/r362-marker.txt
base=https://127.0.0.1
session=/services/session/v1
config=/services/configuration/v2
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
key_unchanged() {
    if cmp -s <(sha256sum "$KEY" | cut -d' ' -f1) "$PWD/key-baseline"; then echo "the encryption key is byte-identical to the baseline"
    else echo "THE ENCRYPTION KEY CHANGED" >&2; exit 4; fi
}
snapshots() { echo "snapshots: $(ls "$KURA"/user/snapshots 2>/dev/null | paste -sd,)"; }
seed_hashes() { (cd "$KURA" && sha256sum user/snapshots/snapshot_*.xml "$MARKER") > "$PWD/$1"; sed 's#^#seeded file: #' "$PWD/$1"; }
seeded() { (cd "$1" && sha256sum -c /srv/yofc-r362/seed-hashes.while-running) | sed 's#^#seeded file under '"$1"': #'; }

# REST: the same session flow as R359 (password login -> xsrf token -> first-login password change -> re-login).
password_login() {
    local value
    if test -e "$PWD/fixture-password"; then value=$(cat "$PWD/fixture-password"); else value=admin; fi
    printf '{"username":"admin","password":"%s"}' "$value" > "$PWD/login-input-$phase"
    status="$("${curl[@]}" -o "$PWD/login-$phase.json" -w '%{http_code}' -c "$cookie" -H 'Content-Type: application/json' --data-binary "@$PWD/login-input-$phase" "$base$session/login/password")"
    echo "login as admin with the fixture password: HTTP $status; $(cut -c1-160 "$PWD/login-$phase.json")"
    test "$status" = 200
}
read_xsrf() {
    status="$("${curl[@]}" -o "$PWD/xsrf-$phase.json" -w '%{http_code}' -b "$cookie" "$base$session/xsrfToken")"; test "$status" = 200
    printf 'X-XSRF-Token: %s\n' "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["xsrfToken"])' "$PWD/xsrf-$phase.json")" > "$header"
}
rest_login() {
    systemctl is-active --quiet kura
    local pid attempt pin
    pid="$(systemctl show -p MainPID --value kura)"; test "$pid" -gt 1
    for attempt in $(seq 1 60); do
        if openssl s_client -connect 127.0.0.1:443 -showcerts </dev/null 2>/dev/null | openssl x509 -out "$PWD/https-$phase.pem" 2>/dev/null; then break; fi
        sleep 2
    done
    openssl x509 -in "$PWD/https-$phase.pem" -noout -subject -enddate -fingerprint -sha256 | sed 's#^#HTTPS certificate: #'
    sha256sum "$PWD/https-$phase.pem" | cut -c1-16 > "$PWD/https-$phase.sha"
    echo "HTTPS certificate file digest: $(cat "$PWD/https-$phase.sha")…"
    if test -e "$PWD/https-baseline.sha"; then
        if cmp -s "$PWD/https-baseline.sha" "$PWD/https-$phase.sha"; then echo "the HTTPS certificate is the one the first installation issued"; else echo "the HTTPS certificate differs from the first installation's"; fi
    fi
    pin="$(openssl x509 -in "$PWD/https-$phase.pem" -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | base64 | tr -d '\n')"
    curl=(curl --silent --show-error --max-time 40 --insecure --pinnedpubkey "sha256//$pin")
    cookie="$PWD/rest-cookie-$phase"; header="$PWD/rest-xsrf-$phase"
    password_login
    read_xsrf
    if python3 -c 'import json,sys; sys.exit(not json.load(open(sys.argv[1]))["passwordChangeNeeded"])' "$PWD/login-$phase.json"; then
        test ! -e "$PWD/fixture-password"
        new="FixtureA9!$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
        printf '%s' "$new" > "$PWD/fixture-password"
        printf '{"currentPassword":"admin","newPassword":"%s"}' "$new" > "$PWD/password-input-$phase"
        status="$("${curl[@]}" -o "$PWD/password-changed-$phase.json" -w '%{http_code}' -b "$cookie" -c "$cookie" -H "@$header" -H 'Content-Type: application/json' --data-binary "@$PWD/password-input-$phase" "$base$session/changePassword")"
        echo "first-login password change: HTTP $status"
        test "$status" = 200 || test "$status" = 204
        password_login
        read_xsrf
        echo "the administrator password is now the fixture password"
    fi
    echo "logged in; passwordChangeNeeded=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["passwordChangeNeeded"])' "$PWD/login-$phase.json")"
}
call() { # label method url [data-file]
    local label=$1 method=$2 url=$3 data=${4:-}
    if test -n "$data"; then
        status="$("${curl[@]}" -o "$PWD/$label-$phase.json" -w '%{http_code}' -b "$cookie" -H "@$header" -H 'Content-Type: application/json' -X "$method" --data-binary "@$data" "$base$url")"
    else
        status="$("${curl[@]}" -o "$PWD/$label-$phase.json" -w '%{http_code}' -b "$cookie" -H "@$header" -X "$method" "$base$url")"
    fi
    printf '%s\t%s\n' "$label" "$status"
    test "$status" = 200
}
readback() {
    rest_login
    call read GET "$config/configurableComponents/configurations"
    python3 - "$PWD/read-$phase.json" <<'PYX'
import json, sys
rows = json.load(open(sys.argv[1]))["configs"]
by = {r['pid']: r for r in rows}
assert 'r362-mem' in by, sorted(by)
props = {k: v['value'] for k, v in by['r362-mem']['properties'].items()}
assert props['db.connector.url'] == 'jdbc:h2:mem:r362', props
assert not by['r362-mem'].get('definition')
print('r362-mem read back after the configure (value submitted at creation, no definition, as at seeding):', props)
PYX
    call bundles GET /services/inventory/v1/bundles
    python3 - "$PWD/bundles-$phase.json" <<'PYX'
import json, sys
b = [x for x in json.load(open(sys.argv[1]))["bundles"] if x["name"] == "org.eclipse.kura.db.h2db.provider"]
print('H2 provider bundle state:', b[0]["state"])
PYX
    status="$("${curl[@]}" -o "$PWD/login-default-$phase.json" -w '%{http_code}' -H 'Content-Type: application/json' --data-binary '{"username":"admin","password":"admin"}' "$base$session/login/password")" || true
    echo "login admin/admin (the factory default) now: HTTP $status; $(cut -c1-160 "$PWD/login-default-$phase.json")"
    if test "$status" = 200; then echo "THE FACTORY DEFAULT PASSWORD WORKS AGAIN" >&2; exit 5; fi
    seeded "$KURA"
    stat -c 'runtime-data marker: %U:%G %a %s bytes' "$KURA/$MARKER"
    cat "$KURA/$MARKER"
    snapshots
}

unpacked_state() {
    # After the unpack the install tree holds the package's factory files only; the user's data is in the
    # published upgrade copy and in the detached old home until postinst restores it.
    echo "install tree: /opt/eclipse/kura -> $(readlink "$KURA"); entries: $(ls -A "$KURA" | paste -sd,)"
    echo "install tree snapshots (factory): $(ls "$KURA"/user/snapshots 2>/dev/null | paste -sd,)"
    seeded /opt/eclipse/.kura-preserve
    seeded /opt/eclipse/.kura-preserve/.old-home
    key_unchanged
    agent
    echo "Agent service: $(systemctl show -p ActiveState -p SubState -p NRestarts kura-management-agent-v2 | paste -sd' ')"
    echo "registry in the upgrade copy: $(paste -sd, /opt/eclipse/.kura-preserve/framework/sibling-install-order 2>/dev/null || echo none)"
    packages
}

case "$phase" in
baseline)
    test "$(stat -c '%i' /)" = "$(cut -d: -f2 root)"
    echo "Root $(cat root)"
    test ! -e "$RETAINED"; test ! -e "$FENCE"; test ! -e /opt/eclipse/.kura-preserve
    packages; kura_unit; key; snapshots; retained; fence; eclipse
    sha256sum "$KEY" | cut -d' ' -f1 > "$PWD/key-baseline"
    bus > "$PWD/dbus.baseline"
    agent
    rest_login
    call tracked-before GET "$config/configurableComponents"
    ;;
seed)
    rest_login
    cat > "$PWD/create-input" <<'JSON'
{"configs":[
 {"factoryPid":"org.eclipse.kura.core.db.H2DbService","pid":"r362-mem","properties":{"db.connector.url":{"value":"jdbc:h2:mem:r362","type":"STRING"}}}
],"takeSnapshot":true}
JSON
    call create POST "$config/factoryComponents" "$PWD/create-input"
    python3 -c 'import secrets; print("r362 runtime-data marker " + secrets.token_hex(24))' | install -m 0644 -o kurad -g kurad /dev/stdin "$KURA/$MARKER"
    stat -c 'runtime-data marker written: %U:%G %a %s bytes' "$KURA/$MARKER"
    cat "$KURA/$MARKER"
    sleep 3
    ;;
seeded)
    rest_login
    call read GET "$config/configurableComponents/configurations"
    python3 - "$PWD/read-$phase.json" <<'PYX'
import json, sys
rows = json.load(open(sys.argv[1]))["configs"]
by = {r['pid']: r for r in rows}
assert 'r362-mem' in by, sorted(by)
props = {k: v['value'] for k, v in by['r362-mem']['properties'].items()}
assert props['db.connector.url'] == 'jdbc:h2:mem:r362', props
print('r362-mem is registered with the value submitted at creation:', props)
PYX
    seed_hashes seed-hashes.while-running
    snapshots
    ;;
unpack-core)
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = installed
    test -z "$(dpkg --audit)"
    systemctl is-active --quiet kura
    echo "version installed: $(dpkg-query -W -f='${Version}' kura-core); version in the deb: $(dpkg-deb -f "$PWD/core.deb" Version)"
    rc=0; dpkg --unpack "$PWD/core.deb" > "$PWD/unpack-core.dpkg" 2>&1 || rc=$?
    grep -vE "^\(Reading database" "$PWD/unpack-core.dpkg" | tail -34 | cut -c1-220
    printf 'dpkg-unpack-core=%s\n' "$rc"; test "$rc" = 0
    echo "package state: $(dpkg-query -W -f='${db:Status-Abbrev} ${db:Status-Status} ${Version}' kura-core)"
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = unpacked
    echo "--- dpkg --audit:"; dpkg --audit 2>&1 | cut -c1-220
    fence
    echo "upgrade recovery copy: $(ls -A /opt/eclipse/.kura-preserve 2>/dev/null | paste -sd, || echo absent)"
    kura_unit
    echo "unit assertion lines: $(grep -hE '^Assert|^Condition' /lib/systemd/system/kura.service | paste -sd';')"
    eclipse
    unpacked_state
    ;;
unpacked-state)
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = unpacked
    unpacked_state
    ;;
cold-unpacked)
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = unpacked
    bus > "$PWD/dbus.cold-unpacked"
    if cmp -s "$PWD/dbus.baseline" "$PWD/dbus.cold-unpacked"; then echo "D-Bus id unchanged: no cold boot" >&2; exit 3; fi
    echo "D-Bus id changed across the cold boot; PID 1 up since $(uptime -s)"
    test "$(stat -c '%i' /)" = "$(cut -d: -f2 root)"
    echo "package state: $(dpkg-query -W -f='${db:Status-Abbrev} ${db:Status-Status} ${Version}' kura-core)"
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = unpacked
    echo "--- dpkg --audit after the cold boot:"; dpkg --audit 2>&1 | cut -c1-220
    fence
    echo "upgrade recovery copy: $(ls -A /opt/eclipse/.kura-preserve 2>/dev/null | paste -sd, || echo absent)"
    kura_unit
    test "$(systemctl show -p MainPID --value kura)" = 0
    echo "--- why Kura did not start at this boot:"
    systemctl show -p LoadState -p ActiveState -p SubState -p Result -p AssertResult -p NRestarts kura | paste -sd' '
    systemctl cat kura.service 2>&1 | grep -nE "^# /|Assert|Condition" | cut -c1-200
    echo "--- generator output for this boot:"
    ls -la /run/systemd/generator /run/systemd/generator.early /run/systemd/generator.late 2>/dev/null | grep -i kura | cut -c1-200 || echo "(no kura generator output)"
    echo "--- journal, kura.service, the newest lines:"
    journalctl --no-pager -o short-iso -u kura.service -n 8 | cut -c1-220
    eclipse
    unpacked_state
    ;;
configure-core)
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = unpacked
    rc=0; dpkg --configure kura-core > "$PWD/configure-core.dpkg" 2>&1 || rc=$?
    grep -vE "^\(Reading database" "$PWD/configure-core.dpkg" | tail -24 | cut -c1-220
    printf 'dpkg-configure-core=%s\n' "$rc"; test "$rc" = 0
    test "$(dpkg-query -W -f='${db:Status-Status} ${Version}' kura-core)" = "installed $(dpkg-deb -f "$PWD/core.deb" Version)"
    test -z "$(dpkg --audit)"
    test ! -e "$FENCE"
    if test -e /opt/eclipse/.kura-preserve; then echo "the upgrade recovery copy is still present after the configure"; else echo "the upgrade recovery copy was retired by the configure"; fi
    key_unchanged
    echo "--- the installer's own account of the configure:"
    grep -hE "Upgrade complete|UPGRADE|INSTALLER|PREPARED|READY|reinstalled|Finished" $(ls -t /var/log/kura_core_install_*.log | head -1) | cut -c1-200
    echo "Kura right after the configure, before any start command: $(systemctl is-active kura || true); $(kura_unit)"
    packages; kura_unit; key; eclipse; snapshots
    seeded "$KURA"
    systemctl start kura
    for attempt in $(seq 1 90); do systemctl is-active --quiet kura && break; sleep 2; done
    sleep 3
    ;;
readback|readback-cold)
    readback
    ;;
agent-after|agent-after-cold)
    agent
    echo "enrollment sockets: $(systemctl is-active kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket | paste -sd' ')"
    echo "key service: $(systemctl is-active kura-key-service.socket kura-key-recovery.service 2>&1 | paste -sd' ')"
    ;;
esac

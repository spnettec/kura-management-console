#!/bin/bash
# R368 guest. Core remove, then the purge is killed while the retained copy is being deleted, a cold boot in that
# state, an install attempt (expected to be refused), the purge resumed, Core and the dependents reinstalled.
set -euo pipefail
umask 077
cd /srv/yofc-r368
test "$(hostname)" = yofc-core-purge-interrupt-r368-20261207
export DEBIAN_FRONTEND=noninteractive
RETAINED=/var/lib/kura-retained
FENCE=/var/lib/kura-key-service/maintenance.json
KEY=/etc/kura/credentials/kura_encryption_key
KURA=/opt/eclipse/kura
FODDER=$KURA/data/purge-fodder
UNIT=r368-core-purge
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
        echo "retained trees: $(du -sh "$RETAINED" 2>/dev/null | cut -f1); files in retained: $(find "$RETAINED" -type f | wc -l); snapshots in retained: $(ls "$RETAINED"/user/snapshots 2>/dev/null | paste -sd,)"
    else
        echo "retained: absent"
    fi
}
staged() { ls -d /var/lib/.kura-retained.purging-* 2>/dev/null || true; }
holder() { ls -d /opt/eclipse/.kura-removed-packages-* 2>/dev/null || echo none; }
staged_state() {
    local s; s=$(staged)
    if test -n "$s"; then echo "staged purge directory: present ($s); files left: $(find $s -type f | wc -l); entries: $(ls -A $s | paste -sd,)"; else echo "staged purge directory: absent"; fi
}
eclipse() { echo "/opt/eclipse: $(ls -A /opt/eclipse 2>/dev/null | paste -sd,)"; echo "holder: $(holder)"; }
kura_unit() { echo "kura.service: unit-file=$(systemctl show -p UnitFileState --value kura.service 2>/dev/null) load=$(systemctl show -p LoadState --value kura.service) active=$(systemctl show -p ActiveState --value kura.service) mainpid=$(systemctl show -p MainPID --value kura.service)"; }
key() { if test -e "$KEY"; then echo "encryption key: $(sha256sum "$KEY" | cut -c1-16)…"; else echo "encryption key: absent"; fi; }
key_unchanged() {
    if cmp -s <(sha256sum "$KEY" | cut -d' ' -f1) "$PWD/key-baseline"; then echo "the encryption key is byte-identical to the baseline"
    else echo "THE ENCRYPTION KEY CHANGED" >&2; exit 4; fi
}
snapshots() { echo "snapshots: $(ls "$KURA"/user/snapshots 2>/dev/null | paste -sd,)"; }
fodder_state() { echo "fodder files: $(find "$FODDER" -type f 2>/dev/null | wc -l) under $FODDER ($(du -sh "$FODDER" 2>/dev/null | cut -f1))"; }
snapshots_anywhere() { echo "snapshot files anywhere under /var/lib or /opt: $(find /var/lib /opt -name 'snapshot_*.xml' 2>/dev/null | paste -sd,)"; }
wait_active() { for attempt in $(seq 1 90); do systemctl is-active --quiet kura && break; sleep 2; done; sleep 3; }

case "$phase" in
baseline)
    test "$(stat -c '%i' /)" = "$(cut -d: -f2 root)"
    echo "Root $(cat root)"
    test ! -e "$RETAINED"; test ! -e "$FENCE"; test -z "$(staged)"
    packages; kura_unit; key; snapshots; retained; fence; eclipse
    sha256sum "$KEY" | cut -d' ' -f1 > "$PWD/key-baseline"
    bus > "$PWD/dbus.baseline"
    agent
    ;;
fodder)
    # Enough small files that the purge's deletion of the retained copy takes seconds, not milliseconds.
    test ! -e "$FODDER"
    time python3 - "$FODDER" <<'PYX'
import os, sys, pwd
base = sys.argv[1]; user = pwd.getpwnam('kurad')
count = 0
for i in range(400000):
    d = os.path.join(base, 'd%02d' % (i // 10000))
    if i % 10000 == 0:
        os.makedirs(d, mode=0o700); os.chown(d, user.pw_uid, user.pw_gid)
    fd = os.open(os.path.join(d, 'f%06d' % i), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600); os.close(fd); count += 1
os.chown(base, user.pw_uid, user.pw_gid)
print('created', count, 'files')
PYX
    test "$(stat -c '%U:%G' "$FODDER")" = kurad:kurad
    fodder_state
    ;;
remove-dependencies)
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = installed
    rc=0; dpkg --remove kura-networking kura-management-ui kura-deployment kura-wires > "$PWD/remove-dependencies.dpkg" 2>&1 || rc=$?
    tail -4 "$PWD/remove-dependencies.dpkg" | cut -c1-200; printf 'dpkg-remove-dependencies=%s\n' "$rc"; test "$rc" = 0
    test -z "$(dpkg --audit)"
    for p in kura-networking kura-management-ui kura-deployment kura-wires; do test "$(dpkg-query -W -f='${db:Status-Status}' "$p")" = config-files; done
    echo "registry after the dependency removal: $(paste -sd, /opt/eclipse/kura/framework/sibling-install-order 2>/dev/null || echo none)"
    kura_unit; packages; fodder_state
    ;;
remove-core)
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = installed
    test -z "$(dpkg --audit)"
    rc=0; dpkg --remove kura-core > "$PWD/remove-core.dpkg" 2>&1 || rc=$?
    printf 'dpkg-remove-core=%s\n' "$rc"; test "$rc" = 0
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = config-files
    test -z "$(dpkg --audit)"
    test -d "$RETAINED"; test -e "$FENCE"; test ! -e "$KURA"; test ! -e /lib/systemd/system/kura.service
    packages; kura_unit; key; retained; fence; eclipse
    key_unchanged
    agent
    ;;
purge-interrupt)
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = config-files
    test -d "$RETAINED"; test -z "$(staged)"
    echo "files in the retained copy before the purge: $(find "$RETAINED" -type f | wc -l)"
    systemd-run --unit=$UNIT --setenv=DEBIAN_FRONTEND=noninteractive -- /usr/bin/dpkg --purge kura-core >/dev/null
    found=
    for attempt in $(seq 1 9000); do
        s=$(staged); if test -n "$s"; then found=$s; break; fi
        if ! systemctl is-active --quiet $UNIT 2>/dev/null; then break; fi
        sleep 0.02
    done
    date '+%T.%N' > "$PWD/kill-time"
    systemctl kill --kill-who=all --signal=KILL $UNIT.service
    for attempt in $(seq 1 50); do systemctl is-active --quiet $UNIT 2>/dev/null || break; sleep 0.2; done
    echo "unit after the kill: $(systemctl show -p ActiveState -p SubState -p Result -p MainPID -p ExecMainCode $UNIT | paste -sd' ')"
    echo "trigger: ${found:+the staged purge directory had appeared}"
    test -n "$found"
    find "$found" -type f | wc -l > "$PWD/staged-files-after-kill"
    staged_state
    echo "retained directory: $(test -e "$RETAINED" && echo present || echo absent)"
    packages; echo "audit:"; dpkg --audit 2>&1 | cut -c1-200
    fence; key_unchanged; eclipse; snapshots_anywhere; agent
    ;;
cold-purging)
    test -n "$(staged)"
    bus > "$PWD/dbus.cold-purging"
    if cmp -s "$PWD/dbus.baseline" "$PWD/dbus.cold-purging"; then echo "D-Bus id unchanged: no cold boot" >&2; exit 3; fi
    echo "D-Bus id changed across the cold boot"
    test "$(stat -c '%i' /)" = "$(cut -d: -f2 root)"
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = config-files
    staged_state; test "$(find $(staged) -type f | wc -l)" = "$(cat "$PWD/staged-files-after-kill")" && echo "the staged directory is exactly as the kill left it"
    packages; echo "audit:"; dpkg --audit 2>&1 | cut -c1-200
    fence; key_unchanged; eclipse; snapshots_anywhere; agent
    ;;
refuse-install)
    test -n "$(staged)"
    rc=0; dpkg -i "$PWD/core.deb" > "$PWD/refuse-install.dpkg" 2>&1 || rc=$?
    grep -i "purge is incomplete\|Resume the original\|error processing" "$PWD/refuse-install.dpkg" | cut -c1-200 | head -3
    printf 'dpkg-install-while-the-purge-is-incomplete=%s (non-zero expected)\n' "$rc"; test "$rc" != 0
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = config-files
    test -n "$(staged)"; test ! -e "$KURA"
    test -z "$(dpkg --audit)"
    ;;
purge-resume)
    test -n "$(staged)"
    echo "files in the staged directory before the resume: $(find $(staged) -type f | wc -l)"
    rc=0; dpkg --purge kura-core > "$PWD/purge-resume.dpkg" 2>&1 || rc=$?
    tail -4 "$PWD/purge-resume.dpkg" | cut -c1-200
    printf 'dpkg-purge-resume=%s\n' "$rc"; test "$rc" = 0
    ! dpkg-query -W kura-core 2>/dev/null
    test -z "$(dpkg --audit)"; test -z "$(staged)"; test ! -e "$RETAINED"
    test -e "$FENCE"
    key_unchanged
    echo "install tree: $(test -e "$KURA" && echo present || echo absent)"
    snapshots_anywhere; fence; eclipse; agent
    ;;
reinstall-core)
    ! dpkg-query -W kura-core 2>/dev/null
    rc=0; apt-get install -y -qq "$PWD/core.deb" > "$PWD/reinstall-core.log" 2>&1 || rc=$?
    tail -4 "$PWD/reinstall-core.log" | cut -c1-200
    printf 'apt-install-core=%s\n' "$rc"; test "$rc" = 0
    test "$(dpkg-query -W -f='${db:Status-Status} ${Version}' kura-core)" = "installed $(dpkg-deb -f "$PWD/core.deb" Version)"
    test -z "$(dpkg --audit)"; test ! -e "$FENCE"; test -e /lib/systemd/system/kura.service
    cmp <(sha256sum "$KEY" | cut -d' ' -f1) <(cut -d' ' -f1 "$PWD/key-baseline") && echo "the encryption key is still byte-identical to the baseline"
    packages; kura_unit; key; retained; fence; eclipse; snapshots
    systemctl start kura; wait_active
    ;;
reinstall-siblings)
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = installed
    systemctl stop kura; test "$(systemctl show -p MainPID --value kura)" = 0
    rc=0; apt-get install -y -qq "$PWD/networking.deb" "$PWD/gwt.deb" "$PWD/deployment.deb" "$PWD/wires.deb" > "$PWD/reinstall-siblings.log" 2>&1 || rc=$?
    tail -4 "$PWD/reinstall-siblings.log" | cut -c1-200
    printf 'apt-install-siblings=%s\n' "$rc"; test "$rc" = 0
    for p in kura-networking kura-management-ui kura-deployment kura-wires; do test "$(dpkg-query -W -f='${db:Status-Status}' "$p")" = installed; done
    test -z "$(dpkg --audit)"
    echo "registry: $(paste -sd, /opt/eclipse/kura/framework/sibling-install-order)"
    systemctl start kura; wait_active
    ;;
identity)
    for attempt in $(seq 1 45); do openssl s_client -connect 127.0.0.1:443 -showcerts </dev/null 2>/dev/null | openssl x509 -out "$PWD/https.pem" 2>/dev/null && break; sleep 2; done
    pin="$(openssl x509 -in "$PWD/https.pem" -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | base64 | tr -d '\n')"
    status="$(curl --silent --show-error --max-time 30 --insecure --pinnedpubkey "sha256//$pin" -o "$PWD/login-admin-admin.json" -w '%{http_code}' -H 'Content-Type: application/json' --data-binary '{"username":"admin","password":"admin"}' https://127.0.0.1/services/session/v1/login/password)" || true
    echo "login admin/admin after the purge and reinstall: HTTP $status; $(cut -c1-160 "$PWD/login-admin-admin.json")"
    ;;
agent-after)
    agent
    echo "enrollment sockets: $(systemctl is-active kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket | paste -sd' ')"
    echo "key service: $(systemctl is-active kura-key-service.socket kura-key-recovery.service 2>&1 | paste -sd' ')"
    ;;
esac

#!/bin/bash
# R360 guest. Core remove -> cold boot -> purge -> cold boot -> reinstall, following the package's own scripts.
set -euo pipefail
umask 077
cd /srv/yofc-r395
test "$(hostname)" = yofc-recovery-input-verify-r395-20261208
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
REC="$PWD/restore-id"
SPOOL=/var/lib/kura-recovery-input
rs() { python3 /usr/lib/kura-management-agent/runtime_setup.py "$@"; }
recovery_files() {
    # the staged inputs as files: works whether or not Core is installed. restore-id = staged by the administrator's
    # root command; restore-id-2 = granted by the administrator and staged by the Agent.
    echo "spool $SPOOL: $(test -d "$SPOOL" && echo "present [$(ls -A "$SPOOL" | paste -sd,)]" || echo absent)"
    for f in "$REC" "$REC-2"; do
        rec=$(cat "$f" 2>/dev/null) || { echo "recovery input ($f): none"; continue; }
        echo "recovery input $rec ($(basename "$f"))"
        if test -d "$SPOOL/$rec"; then (cd "$SPOOL/$rec" && find . -type f | sort | xargs sha256sum); else echo "   spool entry: absent"; fi
    done
    if test -d "$SPOOL/.native-admissions"; then (cd "$SPOOL/.native-admissions" && find . -type f | sort | xargs sha256sum | sed 's#^#   admission: #'); else echo "   admissions: absent"; fi
    echo "recovery-input socket: $(systemctl is-active kura-recovery-input.socket 2>&1) service: $(systemctl is-active kura-recovery-input.service 2>&1)"
    echo "recovery-input paths under /var/lib and /etc/kura: $(find /var/lib /etc/kura -maxdepth 3 -path '*recovery-input*' 2>/dev/null | paste -sd, )"
}
recovery_status() {
    # the product's own read-only answer for the original input (needs Core installed and Kura running)
    local rec; rec=$(cat "$REC")
    if rs recovery-input-status --restore-id "$rec" > "$PWD/recovery-status-$phase.json" 2> "$PWD/recovery-status-$phase.err"; then
        echo "recovery-input-status ($phase): $(cut -c1-420 "$PWD/recovery-status-$phase.json")"
    else
        echo "recovery-input-status ($phase): refused or unavailable: $(tail -c 240 "$PWD/recovery-status-$phase.err" | tr '\n' ' ')"
    fi
}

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
    recovery_files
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
    recovery_files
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
    recovery_files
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
    recovery_files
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
    systemctl stop kura; test "$(systemctl show -p MainPID --value kura)" = 0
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
fresh-status)
    # on a fresh installation the spool does not exist: the Agent's read must now reach the service and get a named
    # answer, and the socket unit must stay healthy (R392: UNKNOWN, then trigger-limit-hit on the release Core)
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = installed
    test ! -e "$SPOOL"
    test "$(systemctl is-active kura-recovery-input.socket)" = active
    python3 -c 'import uuid; print("rec-" + str(uuid.uuid4()))' > "$REC-0"; rec=$(cat "$REC-0")
    rc=0; rs recovery-input-status --restore-id "$rec" > "$PWD/fresh-status.json" 2> "$PWD/fresh-status.err" || rc=$?
    echo "Agent status read for a fresh restore id on the fresh install: rc=$rc; out: $(cut -c1-200 "$PWD/fresh-status.json" | tr '\n' ' '); err: $(tail -c 200 "$PWD/fresh-status.err" | tr '\n' ' ')"
    sleep 1
    echo "socket: $(systemctl is-active kura-recovery-input.socket) result=$(systemctl show -p Result --value kura-recovery-input.socket); service: $(systemctl show -p ActiveState -p Result -p NRestarts -p ExecMainStatus kura-recovery-input.service | paste -sd' ')"
    test "$(systemctl is-active kura-recovery-input.socket)" = active
    test "$(systemctl show -p Result --value kura-recovery-input.socket)" = success
    test "$(systemctl show -p Result --value kura-recovery-input.service)" = success
    grep -q "Snapshot operation refused: FORBIDDEN" "$PWD/fresh-status.err" && echo "named refusal: FORBIDDEN (no grant for this restore id)" || { echo "the answer is not the named FORBIDDEN" >&2; exit 6; }
    recovery_files
    ;;
binding)
    # the validation binding the administrator's grant or staging must name (root; the same modules the service loads)
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = installed
    python3 -I -B - > "$PWD/validation-binding.txt" <<'PYB'
import sys
sys.path.insert(0, "/opt/eclipse/kura/bin")
from kura_key_service import Manager, Lifecycle
lifecycle = Lifecycle(); lifecycle.no_overrides()
print(Manager().validation_component().binding()[1])
PYB
    echo "validation binding: $(cat "$PWD/validation-binding.txt")"
    ;;
stage-recovery)
    # the Agent path: the administrator grants exactly one submission (root command), the Agent stages it
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = installed
    test -s "$PWD/validation-binding.txt"; test ! -e "$REC"
    cp /opt/eclipse/kura/user/snapshots/snapshot_0.xml "$PWD/recovery-snapshot.xml"
    sha=$(sha256sum "$PWD/recovery-snapshot.xml" | cut -d' ' -f1); size=$(stat -c %s "$PWD/recovery-snapshot.xml"); b=$(cat "$PWD/validation-binding.txt")
    echo "factory snapshot: $size bytes, sha256 $sha"
    python3 -c 'import uuid; print("rec-" + str(uuid.uuid4()))' > "$REC"; rec=$(cat "$REC")
    python3 -I -B /opt/eclipse/kura/bin/kura_key_service.py --recovery-input delegate "$rec" "$sha" "$size" plain legacy "$b" > "$PWD/recovery-grant.json" 2> "$PWD/recovery-grant.err" || { cat "$PWD/recovery-grant.err" "$PWD/recovery-grant.json"; exit 4; }
    python3 - "$PWD/recovery-grant.json" "$rec" "$sha" <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); assert d['restoreId'] == sys.argv[2] and d['state'] == 'RECOVERY_INPUT_GRANTED' and d['snapshotSha256'] == sys.argv[3], d
print('grant:', {k: d.get(k) for k in ('restoreId', 'state', 'mode', 'passwordPolicy', 'size')})
PY
    echo "spool after the grant: $(test -d "$SPOOL" && echo present || echo absent)"
    rc=0; rs stage-recovery-input --input "$PWD/recovery-snapshot.xml" --sha256 "$sha" --mode plain --password-policy legacy --restore-id "$rec" > "$PWD/recovery-stage.json" 2> "$PWD/recovery-stage.err" || rc=$?
    cat "$PWD/recovery-stage.err" | tail -c 300; test "$rc" = 0
    python3 - "$PWD/recovery-stage.json" "$rec" "$sha" <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); assert d['restoreId'] == sys.argv[2] and d['state'] == 'RECOVERY_INPUT_STAGED' and d['snapshotSha256'] == sys.argv[3], d
print('staged by the Agent:', {k: d.get(k) for k in ('restoreId', 'state', 'mode', 'passwordPolicy', 'size', 'root')})
PY
    recovery_status; recovery_files
    ;;
stage-recovery-root)
    # the administrator path: the root command stages directly
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = installed
    test -s "$PWD/validation-binding.txt"; test ! -e "$REC-2"
    sha=$(sha256sum "$PWD/recovery-snapshot.xml" | cut -d' ' -f1); b=$(cat "$PWD/validation-binding.txt")
    python3 -c 'import uuid; print("rec-" + str(uuid.uuid4()))' > "$REC-2"; rec=$(cat "$REC-2")
    python3 -I -B /opt/eclipse/kura/bin/kura_key_service.py --recovery-input stage "$rec" "$PWD/recovery-snapshot.xml" "$sha" plain legacy "$b" > "$PWD/recovery-stage-root.json" 2> "$PWD/recovery-stage-root.err" || { cat "$PWD/recovery-stage-root.err"; exit 5; }
    python3 -I -B /opt/eclipse/kura/bin/kura_key_service.py --recovery-input original "$rec" > "$PWD/recovery-original-root.json" 2>&1 || { cat "$PWD/recovery-original-root.json"; exit 5; }
    python3 - "$PWD/recovery-stage-root.json" "$PWD/recovery-original-root.json" "$rec" "$sha" <<'PY'
import json, sys
a, b = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
assert a == b and a['restoreId'] == sys.argv[3] and a['state'] == 'RECOVERY_INPUT_STAGED' and a['snapshotSha256'] == sys.argv[4], (a, b)
print('staged by the root command; original returns the same receipt:', {k: a.get(k) for k in ('restoreId', 'state', 'size', 'root')})
PY
    recovery_files
    ;;
recovery-main-fresh)
    # the sibling with the same shape (kura-recovery-main): a read on the fresh installation must be answered and must
    # not leave the socket unit failed (R394: CONFLICT, then trigger-limit-hit)
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = installed
    test "$(systemctl is-active kura-recovery-main.socket)" = active
    rc=0; python3 /usr/lib/kura-management-agent/runtime_setup.py recovery-main-guarded-status --restore-id rec-11111111-1111-4111-8111-111111111111 > "$PWD/recovery-main-fresh.json" 2> "$PWD/recovery-main-fresh.err" || rc=$?
    echo "Agent guarded-main status read for a fresh restore id: rc=$rc; $(tail -c 200 "$PWD/recovery-main-fresh.err" | tr '\n' ' ')"
    sleep 1
    echo "recovery-main socket: $(systemctl is-active kura-recovery-main.socket) result=$(systemctl show -p Result --value kura-recovery-main.socket); service: $(systemctl show -p ActiveState -p Result -p NRestarts kura-recovery-main.service | paste -sd' ')"
    test "$(systemctl is-active kura-recovery-main.socket)" = active
    test "$(systemctl show -p Result --value kura-recovery-main.socket)" = success
    test "$(systemctl show -p Result --value kura-recovery-main.service)" = success
    ls -ld /var/lib/kura-recovery-launch /var/lib/kura-recovery-input
    ;;
recovery-after)
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = installed
    systemctl is-active --quiet kura
    recovery_status; recovery_files
    python3 - "$PWD/recovery-stage.json" "$PWD/recovery-status-$phase.json" <<'PY'
import json, sys
staged, now = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
same = all(now.get(k) == staged.get(k) for k in ('restoreId', 'state', 'snapshotSha256', 'size', 'bindingSha256'))
print('after the maintenance the Agent reads the original staged input:', same, {k: now.get(k) for k in ('restoreId', 'state', 'snapshotSha256', 'size')})
PY
    for f in "$REC" "$REC-2"; do
        rec=$(cat "$f"); phase_file="$PWD/recovery-original-$phase-$(basename "$f").json"
        if python3 -I -B /opt/eclipse/kura/bin/kura_key_service.py --recovery-input original "$rec" > "$phase_file" 2> "$phase_file.err"; then
            python3 - "$phase_file" "$rec" <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); print('root original', sys.argv[2][:12], {k: d.get(k) for k in ('state', 'snapshotSha256', 'size', 'root')})
PY
        else echo "root original $rec: $(tail -c 200 "$phase_file.err" | tr '\n' ' ')"; fi
    done
    ;;
esac

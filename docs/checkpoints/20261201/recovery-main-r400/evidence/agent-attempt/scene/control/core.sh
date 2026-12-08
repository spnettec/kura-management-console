#!/bin/bash
# R400 guest, release set with the Agent fc703d5: the recovery-main sibling on a fresh installation.
# The launch directory (/var/lib/kura-recovery-launch) is the flag of a controlled recovery selection and does not
# exist on a fresh installation; kura-recovery-main.service is conditioned on it. With the released Agent 23508ca the
# first request on its socket failed the unit (R396: CONFLICT, then trigger-limit-hit).
set -euo pipefail
umask 077
cd /srv/yofc-r400
test "$(hostname)" = yofc-recovery-main-verify-r400-20261208
export DEBIAN_FRONTEND=noninteractive
LAUNCH=/var/lib/kura-recovery-launch
SPOOL=/var/lib/kura-recovery-input
MAIN_SOCKET=kura-recovery-main.socket
MAIN_SERVICE=kura-recovery-main.service
phase=$1

packages() { dpkg-query -W -f="\${Package} \${db:Status-Status} \${Version}\n" kura-core kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires 2>&1; }
rs() { python3 /usr/lib/kura-management-agent/runtime_setup.py "$@"; }
units() {
    printf 'socket %s result=%s; service ActiveState=%s Result=%s InvocationID=[%s] NRestarts=%s; launch directory: %s' \
        "$(systemctl is-active $MAIN_SOCKET)" "$(systemctl show -p Result --value $MAIN_SOCKET)" \
        "$(systemctl show -p ActiveState --value $MAIN_SERVICE)" "$(systemctl show -p Result --value $MAIN_SERVICE)" \
        "$(systemctl show -p InvocationID --value $MAIN_SERVICE)" "$(systemctl show -p NRestarts --value $MAIN_SERVICE)" \
        "$(test -e "$LAUNCH" && stat -c 'present %U:%G %a' "$LAUNCH" || echo absent)"
}
journal() { journalctl -u "$MAIN_SERVICE" -u "$MAIN_SOCKET" --since "-$1" --no-pager -o short-precise 2>&1 | tail -n ${2:-14}; }
recovery_files() {
    echo "spool $SPOOL: $(test -d "$SPOOL" && echo "present [$(ls -A "$SPOOL" | paste -sd,)]" || echo absent)"
    echo "recovery-input socket: $(systemctl is-active kura-recovery-input.socket 2>&1) service: $(systemctl is-active kura-recovery-input.service 2>&1)"
    echo "paths under /var/lib and /etc/kura: $(find /var/lib /etc/kura -maxdepth 3 -path '*recovery-*' 2>/dev/null | paste -sd, )"
}

case "$phase" in
baseline)
    test "$(stat -c '%i' /)" = "$(cut -d: -f2 root)"
    echo "Root $(cat root)"
    packages
    stat -c '%U:%G %a %n' "$LAUNCH" 2>&1 || true
    sha256sum /usr/bin/yofc-management-agent | cut -c1-16
    units; recovery_files
    ;;
fresh-status)
    # unchanged sibling (R396): the Agent's read of the recovery input on the fresh install
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = installed
    test ! -e "$SPOOL"
    test "$(systemctl is-active kura-recovery-input.socket)" = active
    python3 -c 'import uuid; print("rec-" + str(uuid.uuid4()))' > "$PWD/restore-id-0"; rec=$(cat "$PWD/restore-id-0")
    rc=0; rs recovery-input-status --restore-id "$rec" > "$PWD/fresh-status.json" 2> "$PWD/fresh-status.err" || rc=$?
    echo "Agent recovery input status read for a fresh restore id on the fresh install: rc=$rc; out: $(cut -c1-200 "$PWD/fresh-status.json" | tr '\n' ' '); err: $(tail -c 200 "$PWD/fresh-status.err" | tr '\n' ' ')"
    sleep 1
    echo "socket: $(systemctl is-active kura-recovery-input.socket) result=$(systemctl show -p Result --value kura-recovery-input.socket); service: $(systemctl show -p ActiveState -p Result -p NRestarts -p ExecMainStatus kura-recovery-input.service | paste -sd' ')"
    test "$(systemctl is-active kura-recovery-input.socket)" = active
    test "$(systemctl show -p Result --value kura-recovery-input.socket)" = success
    grep -q "Snapshot operation refused: FORBIDDEN" "$PWD/fresh-status.err" && echo "named refusal: FORBIDDEN (no grant for this restore id)" || { echo "the answer is not the named FORBIDDEN" >&2; exit 6; }
    recovery_files
    ;;
recovery-main-fresh)
    # The rough edge. No grant can exist before the launch directory does, so every recovery-main request is the
    # un-granted FORBIDDEN there; the Agent must answer it without the socket, and the units must stay as they were.
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = installed
    test ! -e "$LAUNCH"
    test "$(systemctl is-active $MAIN_SOCKET)" = active
    test "$(systemctl show -p Result --value $MAIN_SOCKET)" = success
    python3 -c 'import uuid; print("rec-" + str(uuid.uuid4()))' > "$PWD/restore-id-main"; rec=$(cat "$PWD/restore-id-main")
    sha=$(sha256sum /dev/null | cut -d' ' -f1)
    echo "before: $(units)"
    refused=0
    for spec in "recovery-main-status --restore-id $rec" \
                "recovery-main-guarded-status --restore-id $rec" \
                "recovery-main-guarded-release-status --restore-id $rec" \
                "recovery-main-start --restore-id $rec --sha256 $sha" \
                "recovery-main-stop --restore-id $rec --sha256 $sha" \
                "recovery-main-guarded-start --restore-id $rec --sha256 $sha --snapshot-id 0" \
                "recovery-main-health --restore-id $rec --cm-sha256 $sha --component-pid 1 --check-id check" \
                "recovery-main-guarded-health --restore-id $rec --normal-sha256 $sha --component-pid 1 --check-id check" \
                "recovery-main-guarded-release --restore-id $rec --normal-sha256 $sha --component-pid 1 --check-id check"; do
        set -- $spec; action=$1; shift
        rc=0; rs "$action" "$@" > "$PWD/main-fresh-$action.json" 2> "$PWD/main-fresh-$action.err" || rc=$?
        echo "$action: rc=$rc out=[$(tr '\n' ' ' < "$PWD/main-fresh-$action.json" | cut -c1-120)] err=[$(tail -c 150 "$PWD/main-fresh-$action.err" | tr '\n' ' ')]"
        test "$rc" = 1; test ! -s "$PWD/main-fresh-$action.json"
        grep -q "Snapshot operation refused: FORBIDDEN" "$PWD/main-fresh-$action.err" && refused=$((refused + 1))
    done
    echo "named refusal FORBIDDEN from $refused of 9 requests (3 reads, 3 writes, 3 health/release)"
    test "$refused" = 9
    # more requests than a start limit burst, inside its interval
    for n in 1 2 3 4 5 6 7 8; do rs recovery-main-guarded-status --restore-id "$rec" >/dev/null 2>&1 || true; done
    sleep 2
    echo "after 17 requests: $(units)"
    echo "journal of the two units in the last 3 minutes:"
    journal 3min 14
    test "$(systemctl is-active $MAIN_SOCKET)" = active
    test "$(systemctl show -p Result --value $MAIN_SOCKET)" = success
    test "$(systemctl show -p ActiveState --value $MAIN_SERVICE)" = inactive
    test -z "$(systemctl show -p InvocationID --value $MAIN_SERVICE)"
    test ! -e "$LAUNCH"
    test -S /run/kura-recovery-main.sock
    systemctl is-active --quiet kura kura-management-agent-v2
    ;;
recovery-main-control)
    # What a client without the fix still does (the released Agent 23508ca in R396): root connects directly, sends the
    # frame of the same un-granted read and waits for a reply.
    test ! -e "$LAUNCH"
    test "$(systemctl is-active $MAIN_SOCKET)" = active
    rec=$(cat "$PWD/restore-id-main")
    rc=0; python3 - "$rec" > "$PWD/main-control.json" 2> "$PWD/main-control.err" <<'PYC' || rc=$?
import socket, struct, sys
payload = ('{"schema":1,"action":"main-guarded-original","restoreId":"%s"}' % sys.argv[1]).encode()
with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
    connection.settimeout(8)
    connection.connect('/run/kura-recovery-main.sock')
    connection.sendall(struct.pack('!I', len(payload)) + payload)
    connection.shutdown(socket.SHUT_WR)
    try:
        data = connection.recv(65536)
        print('reply bytes:', len(data), repr(data[:200]))
    except OSError as error:
        print('no reply:', error)
PYC
    echo "raw request: rc=$rc; $(tr '\n' ' ' < "$PWD/main-control.json" | cut -c1-200)"
    sleep 2
    echo "after the raw request: $(units)"
    echo "journal of the two units in the last minute:"
    journal 1min 14
    test "$(systemctl show -p Result --value $MAIN_SOCKET)" = trigger-limit-hit
    test "$(systemctl is-active $MAIN_SOCKET)" = failed
    # what an operator has to do to get the unit back
    systemctl reset-failed "$MAIN_SOCKET" "$MAIN_SERVICE"
    systemctl start "$MAIN_SOCKET"
    sleep 1
    test "$(systemctl is-active $MAIN_SOCKET)" = active
    test -S /run/kura-recovery-main.sock
    echo "after reset-failed and start: $(units)"
    ;;
recovery-main-present)
    # Once the directory exists (what an administrator's delegate-main command creates first), the service can be
    # triggered: the same un-granted read reaches Kura and Kura answers it.
    test ! -e "$LAUNCH"
    test "$(systemctl is-active $MAIN_SOCKET)" = active
    python3 -I -B - <<'PYL'
import sys
sys.path.insert(0, "/opt/eclipse/kura/bin")
from kura_key_service import Lifecycle
from pathlib import Path
Lifecycle().directory(Path("/var/lib/kura-recovery-launch"), create=True)
print("launch directory created by the product's own lifecycle helper")
PYL
    stat -c '%U:%G %a %n' "$LAUNCH"
    rec=$(cat "$PWD/restore-id-main")
    rc=0; rs recovery-main-guarded-status --restore-id "$rec" > "$PWD/main-present.json" 2> "$PWD/main-present.err" || rc=$?
    echo "Agent guarded-main status read with the directory present: rc=$rc; out=[$(tr '\n' ' ' < "$PWD/main-present.json" | cut -c1-120)] err=[$(tail -c 150 "$PWD/main-present.err" | tr '\n' ' ')]"
    sleep 1
    echo "after: $(units)"
    echo "journal of the service in the last minute:"
    journalctl -u "$MAIN_SERVICE" --since "-1min" --no-pager -o short-precise 2>&1 | tail -n 10
    test "$rc" = 1; test ! -s "$PWD/main-present.json"
    grep -q "Snapshot operation refused: FORBIDDEN" "$PWD/main-present.err" && echo "Kura's own answer for the un-granted id: FORBIDDEN - the same name the Agent gave before the directory existed" || { echo "Kura's answer is not FORBIDDEN" >&2; exit 7; }
    test "$(systemctl is-active $MAIN_SOCKET)" = active
    test "$(systemctl show -p ActiveState --value $MAIN_SERVICE)" = active
    test "$(systemctl show -p MainPID --value $MAIN_SERVICE)" -gt 1
    test ! -e "$LAUNCH/selection.json"; test ! -e "$LAUNCH/.native-commands"
    echo "directory after the request: [$(ls -A "$LAUNCH" | paste -sd,)]"
    systemctl is-active --quiet kura kura-management-agent-v2
    ;;
final-state)
    test -z "$(dpkg --audit)"; echo "audit empty"
    packages
    systemctl is-active kura kura-management-agent-v2 kura-recovery-input.socket "$MAIN_SOCKET" "$MAIN_SERVICE" | paste -sd' '
    units; recovery_files
    dpkg-query -W -f='${Package} ${Version}\n' kura-management-agent
    sha256sum /usr/bin/yofc-management-agent
    ;;
*) echo "unknown phase $phase" >&2; exit 2 ;;
esac

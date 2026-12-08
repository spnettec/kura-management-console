#!/bin/bash
# R400 guest, release set with the Core 0feb0dc936 (the recovery-main service is no longer conditioned on the launch
# directory) and the released Agent 23508ca, which has no answer of its own: every answer below is Kura's.
set -euo pipefail
umask 077
cd /srv/yofc-r400c
test "$(hostname)" = yofc-recovery-main-core-verify-r400-20261208
export DEBIAN_FRONTEND=noninteractive
LAUNCH=/var/lib/kura-recovery-launch
SPOOL=/var/lib/kura-recovery-input
MAIN_SOCKET=kura-recovery-main.socket
MAIN_SERVICE=kura-recovery-main.service
phase=$1

packages() { dpkg-query -W -f="\${Package} \${db:Status-Status} \${Version}\n" kura-core kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires 2>&1; }
rs() { python3 /usr/lib/kura-management-agent/runtime_setup.py "$@"; }
units() {
    printf 'socket %s result=%s; service ActiveState=%s Result=%s ExecMainStatus=%s ExecMainStart=[%s] InvocationID=[%s] NRestarts=%s; launch directory: %s' \
        "$(systemctl is-active $MAIN_SOCKET)" "$(systemctl show -p Result --value $MAIN_SOCKET)" \
        "$(systemctl show -p ActiveState --value $MAIN_SERVICE)" "$(systemctl show -p Result --value $MAIN_SERVICE)" \
        "$(systemctl show -p ExecMainStatus --value $MAIN_SERVICE)" "$(systemctl show -p ExecMainStartTimestamp --value $MAIN_SERVICE)" \
        "$(systemctl show -p InvocationID --value $MAIN_SERVICE)" "$(systemctl show -p NRestarts --value $MAIN_SERVICE)" \
        "$(test -e "$LAUNCH" && stat -c 'present %U:%G %a' "$LAUNCH" || echo absent)"
}
unit_text() { systemctl cat "$MAIN_SERVICE" | grep -vE '^#|^$'; }
recovery_files() {
    echo "spool $SPOOL: $(test -d "$SPOOL" && echo "present [$(ls -A "$SPOOL" | paste -sd,)]" || echo absent)"
    echo "recovery-input socket: $(systemctl is-active kura-recovery-input.socket 2>&1) service: $(systemctl is-active kura-recovery-input.service 2>&1)"
    echo "paths under /var/lib and /etc/kura: $(find /var/lib /etc/kura -maxdepth 3 -path '*recovery-*' 2>/dev/null | paste -sd, )"
}
request() {
    # one Agent command; prints the answer and when the service instance last started
    local action=$1; shift
    local rc=0
    rs "$action" "$@" > "$PWD/main-$phase-$action.json" 2> "$PWD/main-$phase-$action.err" || rc=$?
    echo "$action: rc=$rc out=[$(tr '\n' ' ' < "$PWD/main-$phase-$action.json" | cut -c1-100)] err=[$(tail -c 130 "$PWD/main-$phase-$action.err" | tr '\n' ' ')] instance started [$(systemctl show -p ExecMainStartTimestamp --value $MAIN_SERVICE)]"
    test "$rc" = 1; test ! -s "$PWD/main-$phase-$action.json"
    grep -q "Snapshot operation refused: FORBIDDEN" "$PWD/main-$phase-$action.err"
}

case "$phase" in
baseline)
    test "$(stat -c '%i' /)" = "$(cut -d: -f2 root)"
    echo "Root $(cat root)"
    packages
    sha256sum /usr/bin/yofc-management-agent | cut -c1-16
    unit_text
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
    # The rough edge (R394, R396): on a fresh installation the launch directory does not exist and no grant can. The
    # unit is no longer conditioned on it: each request starts an instance, Kura answers FORBIDDEN and the instance
    # exits. The socket unit must stay healthy through more requests than a start limit burst.
    test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = installed
    test ! -e "$LAUNCH"
    test "$(systemctl is-active $MAIN_SOCKET)" = active
    test "$(systemctl show -p Result --value $MAIN_SOCKET)" = success
    unit_text | grep -qx 'StartLimitIntervalSec=0'
    if unit_text | grep -q '^ConditionPathIsDirectory='; then echo "the unit is still conditioned on the directory" >&2; exit 8; fi
    python3 -c 'import uuid; print("rec-" + str(uuid.uuid4()))' > "$PWD/restore-id-main"; rec=$(cat "$PWD/restore-id-main")
    sha=$(sha256sum /dev/null | cut -d' ' -f1)
    echo "before: $(units)"
    test "$(systemctl show -p ExecMainStartTimestamp --value $MAIN_SERVICE)" = ''
    request recovery-main-status --restore-id "$rec"
    request recovery-main-guarded-status --restore-id "$rec"
    request recovery-main-guarded-release-status --restore-id "$rec"
    request recovery-main-start --restore-id "$rec" --sha256 "$sha"
    request recovery-main-stop --restore-id "$rec" --sha256 "$sha"
    request recovery-main-guarded-start --restore-id "$rec" --sha256 "$sha" --snapshot-id 0
    request recovery-main-health --restore-id "$rec" --cm-sha256 "$sha" --component-pid 1 --check-id check
    request recovery-main-guarded-health --restore-id "$rec" --normal-sha256 "$sha" --component-pid 1 --check-id check
    request recovery-main-guarded-release --restore-id "$rec" --normal-sha256 "$sha" --component-pid 1 --check-id check
    echo "Kura's named refusal FORBIDDEN on 9 of 9 requests (3 reads, 3 writes, 3 health/release); an instance started for each"
    test "$(systemctl show -p ExecMainStartTimestamp --value $MAIN_SERVICE)" != ''
    # more requests than a start limit burst, inside its interval
    for n in 1 2 3 4 5 6 7 8; do rs recovery-main-guarded-status --restore-id "$rec" >/dev/null 2>&1 || true; done
    sleep 2
    echo "after 17 requests: $(units)"
    test "$(systemctl is-active $MAIN_SOCKET)" = active
    test "$(systemctl show -p Result --value $MAIN_SOCKET)" = success
    test "$(systemctl show -p ActiveState --value $MAIN_SERVICE)" = inactive
    test "$(systemctl show -p Result --value $MAIN_SERVICE)" = success
    test "$(systemctl show -p ExecMainStatus --value $MAIN_SERVICE)" = 0
    test "$(systemctl show -p NRestarts --value $MAIN_SERVICE)" = 0
    test "$(systemctl show -p MainPID --value $MAIN_SERVICE)" = 0
    test ! -e "$LAUNCH"
    test -S /run/kura-recovery-main.sock
    systemctl is-active --quiet kura kura-management-agent-v2
    ;;
recovery-main-control)
    # A client other than the Agent: root connects directly and sends the frame of the same un-granted read. With the
    # released Core this one request failed the socket unit (R396; R400 Agent-side scene). The peer is not the Agent,
    # so the handler refuses it before it reads the frame and closes with the request unread - the kernel then resets
    # the connection after the reply (as before this change); the reply and the unit are what matters here.
    test ! -e "$LAUNCH"
    test "$(systemctl is-active $MAIN_SOCKET)" = active
    before=$(systemctl show -p ExecMainStartTimestampMonotonic --value $MAIN_SERVICE)
    python3 "$PWD/raw-read.py" > "$PWD/main-control.json" 2>&1
    cat "$PWD/main-control.json"
    grep -q "reply: {\"error\":\"FORBIDDEN\",\"schema\":1}" "$PWD/main-control.json"
    grep -q "peer uid 0" "$PWD/main-control.json"
    sleep 1
    echo "after the raw request: $(units)"
    test "$(systemctl is-active $MAIN_SOCKET)" = active
    test "$(systemctl show -p Result --value $MAIN_SOCKET)" = success
    test "$(systemctl show -p ActiveState --value $MAIN_SERVICE)" = inactive
    test "$(systemctl show -p ExecMainStatus --value $MAIN_SERVICE)" = 0
    test "$(systemctl show -p ExecMainStartTimestampMonotonic --value $MAIN_SERVICE)" != "$before"
    test ! -e "$LAUNCH"
    ;;
cold-booted)
    # after a cold boot nothing has started the service; the first request again starts an instance
    test ! -e "$LAUNCH"
    systemctl is-active --quiet kura kura-management-agent-v2
    test "$(systemctl show -p ExecMainStartTimestamp --value $MAIN_SERVICE)" = ''
    echo "after the cold boot: $(units)"
    test "$(systemctl is-active $MAIN_SOCKET)" = active
    test "$(systemctl show -p ActiveState --value $MAIN_SERVICE)" = inactive
    rec=$(cat "$PWD/restore-id-main")
    request recovery-main-guarded-status --restore-id "$rec"
    sleep 1
    echo "after the request: $(units)"
    test "$(systemctl is-active $MAIN_SOCKET)" = active
    test "$(systemctl show -p Result --value $MAIN_SOCKET)" = success
    test "$(systemctl show -p ActiveState --value $MAIN_SERVICE)" = inactive
    test "$(systemctl show -p ExecMainStatus --value $MAIN_SERVICE)" = 0
    test ! -e "$LAUNCH"
    ;;
recovery-main-present)
    # Once the directory exists (what an administrator's delegate-main command creates first), an instance stays and
    # serves; the un-granted id is still Kura's FORBIDDEN.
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
    request recovery-main-guarded-status --restore-id "$rec"
    sleep 1
    echo "after: $(units)"
    pid=$(systemctl show -p MainPID --value $MAIN_SERVICE)
    test "$(systemctl is-active $MAIN_SOCKET)" = active
    test "$(systemctl show -p Result --value $MAIN_SOCKET)" = success
    test "$(systemctl show -p ActiveState --value $MAIN_SERVICE)" = active
    test "$pid" -gt 1
    # this instance started with the directory present: in its mount namespace the directory is writable
    nsenter -t "$pid" -m -- bash -ec 'test -d /var/lib/kura-recovery-launch && touch /var/lib/kura-recovery-launch/.r400-probe && rm /var/lib/kura-recovery-launch/.r400-probe && echo "the instance that started with the directory present sees it writable"'
    # the same instance answers the next request
    request recovery-main-guarded-release-status --restore-id "$rec"
    test "$(systemctl show -p MainPID --value $MAIN_SERVICE)" = "$pid"
    test "$(systemctl show -p ActiveState --value $MAIN_SERVICE)" = active
    test ! -e "$LAUNCH/selection.json"; test ! -e "$LAUNCH/.native-commands"
    echo "directory after two requests: [$(ls -A "$LAUNCH" | paste -sd,)]"
    systemctl is-active --quiet kura kura-management-agent-v2
    ;;
final-state)
    test -z "$(dpkg --audit)"; echo "audit empty"
    packages
    systemctl is-active kura kura-management-agent-v2 kura-recovery-input.socket "$MAIN_SOCKET" "$MAIN_SERVICE" | paste -sd' '
    units; recovery_files
    ;;
*) echo "unknown phase $phase" >&2; exit 2 ;;
esac

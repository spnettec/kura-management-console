#!/bin/bash
set -euo pipefail
umask 077
cd /srv/yofc-r257
test "$(hostname)" = yofc-enrolled-loader-transition-r257-20261204
test "$(stat -c %d:%i /)" = "$(cat root)"
sha256sum --status --strict -c machine.sha256
admin=/var/lib/kura-management-agent-admin
runtime=/var/lib/kura-management-agent-runtime
private=/var/lib/yofc-r257
pending="$admin/.source-update-pending.json"
agent=kura-management-agent-v2.service
core=kura.service
agent_deb="$private/agent-next.deb"
core_deb="$private/core-next.deb"
reviewed="$private/reviewed/usr/lib/kura-management-agent/runtime_setup.py"
agent_next=$(dpkg-deb -f "$agent_deb" Version)
core_next=$(dpkg-deb -f "$core_deb" Version)
previous_agent=0.1.0~r248.fe43055-1
previous_core=6.0.0+api2~git20261203204759.195823b-1
init=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["operationId"])' "$admin/initialization.json")
enrollment="$(cat original-request)"
unit_state() { systemctl show -P MainPID "$1"; }
version() { dpkg-query -W -f='${db:Status-Status} ${Version}' "$1"; }
still_stopped() {
    test "$(unit_state "$core")" = 0
    test "$(unit_state "$agent")" = 0
    for service in kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket; do
        test "$(systemctl show -P ActiveState "$service")" = inactive
        test "$(systemctl show -P NConnections "$service")" = 0
    done
}
original_state() {
    test "$(stat -Lc %d:%i /opt/eclipse/kura/data)" = "$(cat original-data-id)"
    sha256sum --status --strict -c original-durable.sha256
}
prepare() {
    python3 -I -B "$reviewed" prepare-installed-core-loader-update --request-id "$1" \
        --initialization-id "$init" --preserve-enrollment "$2" \
        --package "$agent_deb" --sha256 "$(sha256sum "$agent_deb" | cut -d' ' -f1)" \
        --core-package "$core_deb" --core-sha256 "$(sha256sum "$core_deb" | cut -d' ' -f1)"
}
assert_pending() {
    still_stopped
    test "$(readlink "/etc/systemd/system/$agent")" = /dev/null
    sha256sum --status --strict -c pending.sha256
    cmp "$pending" "$admin/source-pairs/$(cat operation.id)/intent.json"
    original_state
}
case "$1" in
prepare)
    sha256sum --status --strict -c next-inputs.sha256
    still_stopped
    test "$(version kura-core)" = "installed $previous_core"
    test "$(version kura-management-agent)" = "installed $previous_agent"
    dpkg --compare-versions "$agent_next" gt "$previous_agent"
    dpkg --compare-versions "$core_next" gt "$previous_core"
    test ! -e "$pending" && test ! -e operation.id
    test -d "$runtime/enrollment"
    stat -Lc '%d:%i' /opt/eclipse/kura/data > original-data-id
    slot="/opt/eclipse/kura/data/management-enrollment/$enrollment"
    find "$slot" "$runtime/enrollment" /opt/eclipse/kura/user/snapshots -type f -print0 | sort -z | xargs -0 sha256sum > original-durable.sha256
    for name in results.sqlite results.sqlite-wal results.sqlite-shm results.sqlite.plan-key remote-management.json; do
        if test -f "$runtime/$name"; then sha256sum "$runtime/$name" >> original-durable.sha256; fi
    done
    for name in enrollment/identity.json remote-management.json results.sqlite; do test -f "$runtime/$name"; done
    python3 - "$runtime/remote-management.json" <<'PY'
import json,sys
assert json.load(open(sys.argv[1]))['enabled'] is False
PY
    negative=$(cat /proc/sys/kernel/random/uuid)
    rc=0
    prepare "$negative" "$(cat /proc/sys/kernel/random/uuid)" || rc=$?
    printf 'foreign enrollment exit=%s\n' "$rc"
    test "$rc" = 1
    test ! -e "$pending"
    test ! -e "$admin/source-pairs/$negative"
    test ! -L "/etc/systemd/system/$agent"
    original_state
    op=$(cat /proc/sys/kernel/random/uuid)
    printf '%s\n' "$op" > operation.id
    prepare "$op" "$enrollment"
    sha256sum "$pending" > pending.sha256
    assert_pending
    ;;
core-unpack)
    assert_pending
    dpkg --unpack "$core_deb"
    test "$(version kura-core)" = "unpacked $core_next"
    still_stopped
    sha256sum --status --strict -c pending.sha256
    ;;
core-configure)
    sha256sum --status --strict -c pending.sha256
    still_stopped
    dpkg --configure kura-core
    test "$(version kura-core)" = "installed $core_next"
    test "$(version kura-management-agent)" = "installed $previous_agent"
    assert_pending
    ;;
agent-unpack)
    assert_pending
    test "$(version kura-core)" = "installed $core_next"
    dpkg --unpack "$agent_deb"
    test "$(version kura-management-agent)" = "unpacked $agent_next"
    test -f "$admin/source-pairs/$(cat operation.id)/admitted.json"
    assert_pending
    ;;
agent-configure)
    assert_pending
    dpkg --configure kura-management-agent
    still_stopped
    test "$(version kura-management-agent)" = "installed $agent_next"
    test ! -e "$pending" && test ! -L "/etc/systemd/system/$agent"
    test -z "$(dpkg --audit)"
    original_state
    for i in 1 2; do
        kura-agent-setup source-update-status --request-id "$(cat operation.id)" --initialization-id "$init"
    done
    printf '%s preserved original file checks\n' "$(wc -l < original-durable.sha256)"
    ;;
*)
    exit 3
    ;;
esac

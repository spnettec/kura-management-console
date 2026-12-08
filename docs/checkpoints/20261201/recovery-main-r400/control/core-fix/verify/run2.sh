#!/bin/bash
# R400 host driver, continuation: the first run stopped at recovery-main-control, whose assertion demanded an orderly
# end of a connection the handler closes with the request unread (a peer that is not the Agent). The phase now records
# the reply and the unit; the remaining steps are those of run.sh.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/recovery-main-core-verify-r400"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
"${d[@]}" cp "$r/control/core.sh" "$id:/srv/yofc-r400c/core.sh"
"${d[@]}" cp "$r/control/raw-read.py" "$id:/srv/yofc-r400c/raw-read.py"
"${d[@]}" cp /tmp/r400-raw.py "$id:/srv/yofc-r400c/raw-read-first.py"
C=("${d[@]}" exec "$id" bash /srv/yofc-r400c/core.sh)
cold() {
    "${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
    for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
    test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
    "${d[@]}" start "$id" >/dev/null
    for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura-management-agent-v2 2>/dev/null && break; sleep 2; done
    if "${g[@]}" systemctl cat kura.service >/dev/null 2>&1; then for attempt in $(seq 1 90); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done || true; fi
    sleep 5
}
record recovery-main-control-2 "${C[@]}" recovery-main-control
cold
record cold-booted "${C[@]}" cold-booted
record recovery-main-present "${C[@]}" recovery-main-present
record final-state "${C[@]}" final-state
mkdir -p "$r/evidence/guest"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' -C /srv/yofc-r400c . | tar -xf - -C "$r/evidence/guest"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r400-recovery-main-core []'
"${d[@]}" rm "$id"
echo "removed container yofc-recovery-main-core-verify-r400-20261208 after the round; evidence archived" > "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
df -k . > "$r/evidence/host-after"
echo "=== r400 core continuation done $(date +%H:%M:%S)"

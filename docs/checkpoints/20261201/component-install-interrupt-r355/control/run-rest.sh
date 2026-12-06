#!/bin/bash
# The remaining rounds after the operator recovery, strictly in sequence. No script is edited while this runs.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
r=.management-restart-20261201/component-install-interrupt-r355
d=(docker --context orbstack); id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record() { "$r/control/record.sh" "$@"; }
c="$r/control/cycle.sh"
"${d[@]}" cp "$r/control/guest.sh" "$id:/srv/yofc-r355/guest.sh"
rc=1
for attempt in $(seq 1 20); do rc=0; "${d[@]}" exec "$id" bash /srv/yofc-r355/main.sh > /tmp/r355-recovery-main.out 2>&1 || rc=$?; test "$rc" = 0 && break; sleep 3; done
record operator-recovery-main-2 cat /tmp/r355-recovery-main.out
grep -q "Recovery HTTPS 200" "$r/evidence/operator-recovery-main-2.log"

# Position: never started. Free the label of the two failed first steps.
if test -e "$r/evidence/position-install-purge-clean.log"; then
    mv "$r/evidence/position-install-purge-clean.log" "$r/evidence/position-install-purge-clean.failed-scene-not-clean-2.log"
fi
START=0 END=99 bash "$c" kura-position position position

# Deployment: round A again with a real cold boot (round B passed earlier and is kept).
START=0 END=7 RUN=r3 bash "$c" kura-deployment deployment deployment deployment-r3

# Wires: the complete round again.
START=0 END=99 RUN=r2 bash "$c" kura-wires wires wires wires-r2

# Final cold boot and state.
"${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
"${d[@]}" start "$id" >/dev/null
for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
record final-state "${g[@]}" bash -ec 'dpkg-query -W -f="\${Package} \${db:Status-Status} \${Version}\n" kura-core kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires kura-position; test -z "$(dpkg --audit)"; echo audit-end; printf "Registry="; paste -sd, /opt/eclipse/kura/framework/sibling-install-order; echo; cat /srv/yofc-r355/root; stat -c "Root %d:%i" /; sha256sum /etc/machine-id; cd /srv/yofc-r355 && sha256sum /opt/eclipse/kura/user/snapshots/snapshot_*.xml | diff snapshots-before.sha256 - && echo snapshots-unchanged-since-install'
record final-main "${d[@]}" exec "$id" bash /srv/yofc-r355/main.sh
echo "=== recover-and-run done $(date +%H:%M:%S)"

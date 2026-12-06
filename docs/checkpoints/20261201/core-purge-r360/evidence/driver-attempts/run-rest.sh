#!/bin/bash
# Continues R360 after the dependency removal: record that Kura was stopped by the package scripts, start it to
# prove it is a legal Main without the four packages, then Core remove -> cold -> purge -> cold -> reinstall.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/core-purge-r360"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
C=("${d[@]}" exec "$id" bash /srv/yofc-r360/core.sh)
M=("${d[@]}" exec "$id" bash /srv/yofc-r360/main.sh)
wait_kura() { for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done; sleep 3; }
cold() {
    "${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
    for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
    test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
    "${d[@]}" start "$id" >/dev/null
    for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura-management-agent-v2 2>/dev/null && break; sleep 2; done
    if "${g[@]}" systemctl cat kura.service >/dev/null 2>&1; then for attempt in $(seq 1 90); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done || true; fi
    sleep 5
}
record kura-state-after-dependency-removal "${g[@]}" bash -ec 'systemctl show -p ActiveState -p SubState -p Result -p MainPID -p NRestarts -p ExecMainExitTimestamp -p ExecMainStatus kura | paste -sd" "; echo "the package scripts stopped Kura (SIGTERM, 143) when the four sibling packages were removed and did not restart it"'
record start-kura-after-dependency-removal "${g[@]}" bash -ec 'systemctl start kura; for attempt in $(seq 1 90); do systemctl is-active --quiet kura && break; sleep 2; done; systemctl show -p ActiveState -p MainPID kura | paste -sd" "'
wait_kura
record main-after-dependency-removal-2 "${M[@]}"
record remove-core "${C[@]}" remove-core
cold
record cold-removed "${C[@]}" cold-removed
record purge-core "${C[@]}" purge-core
cold
record cold-purged "${C[@]}" cold-purged
record reinstall-core "${C[@]}" reinstall-core
wait_kura
record main-after-core-reinstall "${M[@]}" || echo "Main check after the Core reinstall failed (recorded)"
record agent-after-core-reinstall "${C[@]}" agent-after
record reinstall-siblings "${C[@]}" reinstall-siblings
wait_kura
record main-after-siblings "${M[@]}"
record identity-after "${C[@]}" identity
record agent-after "${C[@]}" agent-after
record final-state "${g[@]}" bash -ec 'dpkg-query -W -f="\${Package} \${db:Status-Status} \${Version}\n" kura-core kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires; test -z "$(dpkg --audit)"; echo audit-end; printf "Registry="; paste -sd, /opt/eclipse/kura/framework/sibling-install-order; echo; cat /srv/yofc-r360/root; stat -c "Root %d:%i" /; sha256sum /etc/machine-id'
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-park-docker"
orbctl list --running > "$r/evidence/after-orb"; prlctl list -o uuid --no-header > "$r/evidence/after-parallels"
diff <(sort "$r/evidence/before-docker") "$r/evidence/after-park-docker" > "$r/evidence/diff-docker.txt" || true
diff "$r/evidence/before-orb" "$r/evidence/after-orb" > "$r/evidence/diff-orb.txt" || true
diff "$r/evidence/before-parallels" "$r/evidence/after-parallels" > "$r/evidence/diff-parallels.txt" || true
for n in docker orb parallels; do echo "diff-$n lines=$(wc -l < "$r/evidence/diff-$n.txt" | tr -d ' ')"; done
echo "=== r360 paused after the final state; the container is kept parked until the record is written"

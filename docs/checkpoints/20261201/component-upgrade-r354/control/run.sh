#!/bin/bash
# Host driver for the whole round: start the parked container, upgrade the four packages in place,
# cold boot, check the final state, park, and prove nothing else changed.
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); b=$(cd "$r/.." && pwd); e="$r/evidence"
d=(docker --context orbstack); id=$(cat "$e/id"); g=("${d[@]}" exec -i "$id")
name=yofc-component-purge-interrupt-r353-20261207
record() { "$r/control/record.sh" "$@"; }
wait_ready() {
    for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura-management-agent-v2 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && return 0; sleep 2; done
    return 1
}
case "${1:-all}" in
prepare)
    record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
    df -k . > "$e/host-before"
    "${d[@]}" ps --format '{{.ID}} {{.Names}}' | grep -v "$name" | sort > "$e/before-docker"
    orbctl list --running > "$e/before-orb"; prlctl list -o uuid --no-header > "$e/before-parallels"
    test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited
    record start "${d[@]}" start "$id"
    wait_ready
    record start-state "${g[@]}" bash -ec 'dpkg-query -W -f="\${Package} \${db:Status-Status} \${Version}\n" kura-core kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires kura-position; test -z "$(dpkg --audit)"; printf "Registry="; paste -sd, /opt/eclipse/kura/framework/sibling-install-order; echo; cat /srv/yofc-r353/root; stat -c "Root %d:%i" /; sha256sum /etc/machine-id'
    record start-main "${g[@]}" bash /srv/yofc-r353/main.sh
    ;;
upgrade)
    for row in "kura-management-ui management-ui gwt" "kura-deployment deployment deployment" "kura-wires wires wires" "kura-position position position"; do
        read -r pkg name role <<< "$row"
        bash "$r/control/cycle-upgrade.sh" "$pkg" "$name" "$role"
    done
    ;;
cold)
    "${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
    for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
    test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
    "${d[@]}" start "$id" >/dev/null
    wait_ready
    record cold-final "${g[@]}" bash /srv/yofc-r353/upgrade-guest.sh kura-management-ui management-ui cold-final gwt
    record cold-final-main "${g[@]}" bash /srv/yofc-r353/main.sh
    ;;
finish)
    record park bash "$b/component-purge-interrupt-r353/control/scene.sh" park
    record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
    "${d[@]}" ps --format '{{.ID}} {{.Names}}' | grep -v "$name" | sort > "$e/after-docker"
    orbctl list --running > "$e/after-orb"; prlctl list -o uuid --no-header > "$e/after-parallels"
    for n in docker orb parallels; do diff "$e/before-$n" "$e/after-$n" > "$e/diff-$n.txt"; echo "diff-$n lines=$(wc -l < "$e/diff-$n.txt" | tr -d ' ')"; done
    df -k . > "$e/host-after"
    ;;
esac

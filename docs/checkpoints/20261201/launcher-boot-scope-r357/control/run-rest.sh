#!/bin/bash
# Continues after prepare.sh: for each package, purge, unpack, cold boot, read the launcher lines of the CURRENT
# Main invocation, configure. Then the final state, park, removal and the environment comparison.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
r=.management-restart-20261201/launcher-boot-scope-r357; b=.management-restart-20261201
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
"${d[@]}" cp "$r/control/main-gated.sh" "$id:/srv/yofc-r357/main-gated.sh"
"${d[@]}" cp "$r/control/guest357.sh" "$id:/srv/yofc-r357/guest357.sh"
P=("${d[@]}" exec "$id" bash /srv/yofc-r357/guest357.sh)
cold() {
    "${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
    for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
    test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
    "${d[@]}" start "$id" >/dev/null
    for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura-management-agent-v2 2>/dev/null && break; sleep 2; done
    for attempt in $(seq 1 90); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done || true
    sleep 3
}
for row in "kura-management-ui management-ui gwt" "kura-wires wires wires" "kura-position position position" "kura-artemis artemis artemis" "kura-deployment deployment deployment"; do
    read -r pkg name role <<< "$row"
    record "scope-$name-unpack" "${P[@]}" "$pkg" "$name" "$role" unpack
    cold
    record "scope-$name-cold" "${P[@]}" "$pkg" "$name" "$role" cold-evidence
    if test "$name" = deployment; then M=("${d[@]}" exec "$id" bash /srv/yofc-r357/main-gated.sh); else M=("${d[@]}" exec "$id" bash /srv/yofc-r357/main-unconfigured.sh); fi
    record "scope-$name-cold-main" "${M[@]}"
    record "scope-$name-configure" "${P[@]}" "$pkg" "$name" "$role" configure
    for attempt in $(seq 1 90); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
    record "scope-$name-configured-main" "${d[@]}" exec "$id" bash /srv/yofc-r357/main.sh
done
record final-state "${g[@]}" bash -ec 'dpkg-query -W -f="\${Package} \${db:Status-Status} \${Version}\n" kura-core kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires kura-artemis kura-position; test -z "$(dpkg --audit)"; echo audit-end; printf "Registry="; paste -sd, /opt/eclipse/kura/framework/sibling-install-order; echo; stat -c "Root %d:%i" /'
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-park-docker"
orbctl list --running > "$r/evidence/after-orb"; prlctl list -o uuid --no-header > "$r/evidence/after-parallels"
diff "$r/evidence/before-docker" "$r/evidence/after-park-docker" > "$r/evidence/diff-docker.txt" || true
diff "$r/evidence/before-orb" "$r/evidence/after-orb" > "$r/evidence/diff-orb.txt" || true
diff "$r/evidence/before-parallels" "$r/evidence/after-parallels" > "$r/evidence/diff-parallels.txt" || true
for n in docker orb parallels; do echo "diff-$n lines=$(wc -l < "$r/evidence/diff-$n.txt" | tr -d ' ')"; done
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r357-launcher-boot-scope []'
"${d[@]}" rm "$id"
if "${d[@]}" container inspect "$id" >/dev/null 2>&1; then echo "container still present" >&2; exit 1; fi
echo "removed container yofc-launcher-boot-scope-r357-20261207 after the round; evidence archived" > "$r/evidence/container-removed.log"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-removal-docker"
diff "$r/evidence/before-docker" "$r/evidence/after-removal-docker" && echo "running containers identical to the list before the scene" | tee -a "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
df -k . > "$r/evidence/host-after"
echo "=== r357 done $(date +%H:%M:%S)"

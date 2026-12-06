#!/bin/bash
# Stage 2: the in-place upgrade with its cold boot, one more cold boot for the final state, then the wrap-up.
set -euo pipefail
cd /Users/heyoulin/iot-kura-develop/git
r=.management-restart-20261201/component-artemis-r356e; b=.management-restart-20261201
d=(docker --context orbstack); id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record() { "$r/control/record.sh" "$@"; }
bash "$r/control/run-upgrade.sh"
"${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
"${d[@]}" start "$id" >/dev/null
for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
record final-state "${g[@]}" bash -ec 'dpkg-query -W -f="\${Package} \${db:Status-Status} \${Version}\n" kura-core kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires kura-artemis; test -z "$(dpkg --audit)"; echo audit-end; printf "Registry="; paste -sd, /opt/eclipse/kura/framework/sibling-install-order; echo; cat /srv/yofc-r356e/root; stat -c "Root %d:%i" /; sha256sum /etc/machine-id; cd /srv/yofc-r356e && sha256sum /opt/eclipse/kura/user/snapshots/snapshot_*.xml | diff snapshots-before.sha256 - && echo snapshots-unchanged-since-install'
record final-main "${d[@]}" exec "$id" bash /srv/yofc-r356e/main.sh

mkdir -p "$r/evidence/guest"
for f in root machine.sha256 snapshots-before.sha256 successors.sha256; do "${d[@]}" cp "$id:/srv/yofc-r356e/$f" "$r/evidence/guest/$f"; done
w=kura-artemis; mkdir -p "$r/evidence/guest/$w"
for f in seed.payload installed-registry other-siblings seed.retained dbus.before-i dbus.cold-i dbus.before-u dbus.cold-u; do "${d[@]}" cp "$id:/srv/yofc-r356e/$w/$f" "$r/evidence/guest/$w/$f" 2>/dev/null || true; done
for f in seed.payload on-disk.payload cold.payload configured.payload interrupt.dpkg resume.dpkg seed.retained; do "${d[@]}" cp "$id:/srv/yofc-r356e/$w/i/$f" "$r/evidence/guest/$w/i-$f" 2>/dev/null || true; done
for f in seed.payload unpacked.payload cold.payload configured.payload downgraded.payload unpack.dpkg configure.dpkg upgrade.dpkg downgrade.dpkg baseline.registry; do "${d[@]}" cp "$id:/srv/yofc-r356e/$w/u/$f" "$r/evidence/guest/$w/u-$f" 2>/dev/null || true; done
for f in old.paths new.paths cold.paths old.hashes new.hashes cold.hashes seed.retained upgraded.retained cold.retained upgrade.dpkg old.registry; do "${d[@]}" cp "$id:/srv/yofc-r356e/$w/upgrade/$f" "$r/evidence/guest/$w/up-$f" 2>/dev/null || true; done
for phase in i u; do cmp -s "$r/evidence/guest/$w/dbus.before-$phase" "$r/evidence/guest/$w/dbus.cold-$phase" && { echo "no cold boot in round $phase" >&2; exit 3; } || true; done
echo "D-Bus ids changed across both cold boots (guest copies)"

record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-park-docker"
orbctl list --running > "$r/evidence/after-orb"; prlctl list -o uuid --no-header > "$r/evidence/after-parallels"
diff <(grep -v yofc-component-artemis-r356e-20261207 "$r/evidence/before-docker" | sort) "$r/evidence/after-park-docker" > "$r/evidence/diff-docker.txt" || true
diff "$r/evidence/before-orb" "$r/evidence/after-orb" > "$r/evidence/diff-orb.txt" || true
diff "$r/evidence/before-parallels" "$r/evidence/after-parallels" > "$r/evidence/diff-parallels.txt" || true
for n in docker orb parallels; do echo "diff-$n lines=$(wc -l < "$r/evidence/diff-$n.txt" | tr -d ' ')"; done
record container-removed bash "$r/control/remove-container.sh"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-removal-docker"
diff <(grep -v yofc-component-artemis-r356e-20261207 "$r/evidence/before-docker" | sort) "$r/evidence/after-removal-docker" && echo "running containers identical to the list before the scene"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical"
df -k . > "$r/evidence/host-after"
echo "=== stage 2 done $(date +%H:%M:%S)"

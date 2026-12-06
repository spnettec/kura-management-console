#!/bin/bash
# R364 host driver: release set + Position + Artemis, five successors, then for each of the five packages the
# interrupted-upgrade cycle (cycle.sh), one final cold boot, the copy-out BEFORE the park, and the removal.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/sibling-upgrade-interrupt-r364"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
"${d[@]}" cp "$r/control/vm-install.sh" "$id:/srv/yofc-r364/vm-install.sh"
record install "${g[@]}" bash -s < "$r/control/install.sh"
for f in x.sh main.sh main-unconfigured.sh main-gated.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r364/$f"; done
record identity-anchor "${g[@]}" bash -ec 'cd /srv/yofc-r364; test ! -e root; stat -c "%d:%i" / > root; sha256sum /etc/machine-id > machine.sha256; cat root'
wait_kura() { for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done; sleep 3; }
wait_kura
record installed-main "${d[@]}" exec "$id" bash /srv/yofc-r364/main.sh
record extra-packages "${g[@]}" bash -ec 'cd /srv/yofc-r364; systemctl stop kura; test "$(systemctl show -p MainPID --value kura)" = 0; for role in triton yofc-runtime camel opcua cloud container; do dpkg -i "$role.deb" > "extra-$role.dpkg" 2>&1 || { cat "extra-$role.dpkg"; exit 1; }; grep -E "^(Setting up|Unpacking)" "extra-$role.dpkg" | head -1; done; test -z "$(dpkg --audit)"; dpkg-query -W -f="\${Package} \${db:Status-Status} \${Version}\n" kura-triton kura-yofc-runtime kura-camel kura-opcua kura-cloud kura-container; printf "Registry="; paste -sd, /opt/eclipse/kura/framework/sibling-install-order; echo; systemctl start kura'
# the successors built from the same commits in R325 (the six sibling packages)
: > "$r/evidence/successors.sha256"
while read -r role source; do
    "${d[@]}" cp "$b/$source" "$id:/srv/yofc-r364/$role-successor.deb"
    digest=$(shasum -a 256 "$b/$source" | cut -d' ' -f1)
    printf '%s  /srv/yofc-r364/%s-successor.deb\n' "$digest" "$role" >> "$r/evidence/successors.sha256"
done <<'ROWS'
triton sibling-upgrade-r325/artifacts/kura-triton-r325.deb
yofc-runtime sibling-upgrade-r325/artifacts/kura-yofc-runtime-r325.deb
camel sibling-upgrade-r325/artifacts/kura-camel-r325.deb
opcua sibling-upgrade-r325/artifacts/kura-opcua-r325.deb
cloud sibling-upgrade-r325/artifacts/kura-cloud-r325.deb
container sibling-upgrade-r325/artifacts/kura-container-r325.deb
ROWS
"${d[@]}" cp "$r/evidence/successors.sha256" "$id:/srv/yofc-r364/successors.sha256"
record successors-staged "${g[@]}" bash -ec 'cd /srv/yofc-r364; sha256sum --strict --check successors.sha256; for role in triton yofc-runtime camel opcua cloud container; do printf "%s: release %s -> successor %s\n" "$role" "$(dpkg-deb -f $role.deb Version)" "$(dpkg-deb -f $role-successor.deb Version)"; test "$(dpkg-deb -f $role.deb Package)" = "$(dpkg-deb -f $role-successor.deb Package)"; dpkg --compare-versions "$(dpkg-deb -f $role-successor.deb Version)" gt "$(dpkg-deb -f $role.deb Version)"; done'
wait_kura
record installed-main-2 "${d[@]}" exec "$id" bash /srv/yofc-r364/main.sh
for row in "kura-triton triton triton" "kura-yofc-runtime yofc-runtime yofc-runtime" "kura-camel camel camel" "kura-opcua opcua opcua" "kura-cloud cloud cloud" "kura-container container container"; do
    read -r pkg name role <<< "$row"
    bash "$r/control/cycle.sh" "$pkg" "$name" "$role"
done
X=("${d[@]}" exec "$id" bash /srv/yofc-r364/x.sh kura-triton triton)
record pre-final "${X[@]}" pre-final triton
"${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
"${d[@]}" start "$id" >/dev/null
for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura-management-agent-v2 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
sleep 5
record final "${X[@]}" final triton
record final-main "${d[@]}" exec "$id" bash /srv/yofc-r364/main.sh
mkdir -p "$r/evidence/guest"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' -C /srv/yofc-r364 . | tar -xf - -C "$r/evidence/guest"
record copy-out bash -ec "echo \"guest files copied: \$(find '$r/evidence/guest' -type f | wc -l | tr -d ' ')\"; test -e '$r/evidence/guest/successors.sha256'; test -z \"\$(find '$r/evidence/guest' -name '*.deb')\"; echo 'no package file was copied'; du -sh '$r/evidence/guest' | cut -f1"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-park-docker"
orbctl list --running > "$r/evidence/after-orb"; prlctl list -o uuid --no-header > "$r/evidence/after-parallels"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r364-sibling-upgrade-interrupt []'
"${d[@]}" rm "$id"
if "${d[@]}" container inspect "$id" >/dev/null 2>&1; then echo "container still present" >&2; exit 1; fi
echo "removed container yofc-sibling-upgrade-interrupt-r364-20261207 after the round; evidence archived" > "$r/evidence/container-removed.log"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-removal-docker"
diff <(sort "$r/evidence/before-docker") "$r/evidence/after-removal-docker" && echo "no container of this round is running" | tee -a "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
diff <(sort "$r/evidence/before-docker") "$r/evidence/after-park-docker" > "$r/evidence/diff-docker.txt" || true
diff "$r/evidence/before-orb" "$r/evidence/after-orb" > "$r/evidence/diff-orb.txt" || true
diff "$r/evidence/before-parallels" "$r/evidence/after-parallels" > "$r/evidence/diff-parallels.txt" || true
df -k . > "$r/evidence/host-after"
echo "=== r364 done $(date +%H:%M:%S)"

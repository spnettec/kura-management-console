#!/bin/bash
# R365 host driver: fresh container, the installer up to the Agent package, the Core dpkg -i in a transient unit
# killed (whole cgroup) at a marker line of the installer log, the state recorded, one cold boot, the state again,
# dpkg --configure plus the installer's remaining steps, a legal Main, one more cold boot, the copy-out BEFORE the
# park, and the removal. MARKER/COUNT select the kill point (default: the first PREPARED line).
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/core-install-interrupt-r365"
marker=${MARKER:-PREPARED}; count=${COUNT:-1}
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
for f in vm-install.sh inst-a.sh inst-b.sh state.sh agent.sh main.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r365/$f"; done
record identity-anchor "${g[@]}" bash -ec 'cd /srv/yofc-r365; test ! -e root; stat -c "%d:%i" / > root; sha256sum /etc/machine-id > machine.sha256; cat root'
record install-a "${g[@]}" bash -ec "cd /srv/yofc-r365; bash inst-a.sh $marker $count"
record state-killed "${d[@]}" exec "$id" bash /srv/yofc-r365/state.sh killed
"${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
"${d[@]}" start "$id" >/dev/null
for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && break; sleep 2; done
sleep 8
record state-cold "${d[@]}" exec "$id" bash /srv/yofc-r365/state.sh cold
record install-b "${g[@]}" bash -ec "cd /srv/yofc-r365; bash inst-b.sh $marker $count"
wait_kura() { for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done; sleep 3; }
wait_kura
record installed-main "${d[@]}" exec "$id" bash /srv/yofc-r365/main.sh
record agent-status "${d[@]}" exec "$id" bash /srv/yofc-r365/agent.sh
record final-state "${g[@]}" bash -ec 'dpkg-query -W -f="\${Package} \${db:Status-Status} \${Version}\n" kura-core kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires; test -z "$(dpkg --audit)"; echo audit-end; test ! -e /var/lib/kura-key-service/maintenance.json && echo "fence: absent"; printf "Registry="; paste -sd, /opt/eclipse/kura/framework/sibling-install-order; echo; cat /srv/yofc-r365/root; stat -c "Root %d:%i" /; sha256sum /etc/machine-id'
"${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
"${d[@]}" start "$id" >/dev/null
for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
wait_kura
record main-after-cold "${d[@]}" exec "$id" bash /srv/yofc-r365/main.sh
record agent-after-cold "${d[@]}" exec "$id" bash /srv/yofc-r365/agent.sh
mkdir -p "$r/evidence/guest"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' -C /srv/yofc-r365 . | tar -xf - -C "$r/evidence/guest"
"${g[@]}" bash -ec 'tar -cf - /var/log/kura_core_install_*.log' | tar -xf - -C "$r/evidence/guest"
"${g[@]}" bash -ec 'tar -cf - -C / var/log/kura.log var/log/dpkg.log' | tar -xf - -C "$r/evidence/guest"
record copy-out bash -ec "echo \"guest files copied: \$(find '$r/evidence/guest' -type f | wc -l | tr -d ' ')\"; test -e '$r/evidence/guest/installer-log-at-the-kill'; test -z \"\$(find '$r/evidence/guest' -name '*.deb')\"; echo 'no package file was copied'; du -sh '$r/evidence/guest' | cut -f1"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-park-docker"
orbctl list --running > "$r/evidence/after-orb"; prlctl list -o uuid --no-header > "$r/evidence/after-parallels"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r365-core-install-interrupt []'
"${d[@]}" rm "$id"
if "${d[@]}" container inspect "$id" >/dev/null 2>&1; then echo "container still present" >&2; exit 1; fi
echo "removed container yofc-core-install-interrupt-r365-20261207 after the round; evidence archived" > "$r/evidence/container-removed.log"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-removal-docker"
diff <(sort "$r/evidence/before-docker") "$r/evidence/after-removal-docker" && echo "no container of this round is running" | tee -a "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
diff <(sort "$r/evidence/before-docker") "$r/evidence/after-park-docker" > "$r/evidence/diff-docker.txt" || true
diff "$r/evidence/before-orb" "$r/evidence/after-orb" > "$r/evidence/diff-orb.txt" || true
diff "$r/evidence/before-parallels" "$r/evidence/after-parallels" > "$r/evidence/diff-parallels.txt" || true
df -k . > "$r/evidence/host-after"
echo "=== r365 done $(date +%H:%M:%S)"

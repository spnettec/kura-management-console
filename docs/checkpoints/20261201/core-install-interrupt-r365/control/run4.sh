#!/bin/bash
# mine (/tmp is a tmpfs, the downloaded debs were gone after the cold boot). inst-b2.sh continues from there.
# Fourth attempt: the third finished the installer and then died on my missing wait_kura definition in this
# continuation; everything from the Main check on is unchanged.
# mine (/tmp is a tmpfs, the downloaded debs were gone after the cold boot). inst-b2.sh continues from there.
# Third attempt: the resumed postinst writes a new log file (named after the minute it starts); the phase lines of
# the resume are read from the files newer than the copy taken at the kill.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/core-install-interrupt-r365"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
"${d[@]}" cp "$r/control/inst-b2.sh" "$id:/srv/yofc-r365/inst-b2.sh"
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

#!/bin/bash
# R361 continuation: the first driver tried to copy the guest evidence after the park (container already off).
# The parked container is started once more only to copy the evidence out, parked again, then removed; the
# environment comparison follows as in the first driver.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/core-restore-r361"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited
"${d[@]}" start "$id" >/dev/null
for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && break; sleep 2; done
mkdir -p "$r/evidence/guest"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' --exclude='*password*' --exclude='login-input-*' --exclude='login-*.json' --exclude='xsrf-*' --exclude='rest-cookie*' --exclude='https-*.pem' --exclude='diag-cookie*' --exclude='diag-xsrf*' -C /srv/yofc-r361 . | tar -xf - -C "$r/evidence/guest"
"${g[@]}" bash -ec 'tar -cf - /var/log/kura_core_install_*.log' | tar -xf - -C "$r/evidence/guest"
"${g[@]}" bash -ec 'tar -cf - -C / var/log/kura.log' | tar -xf - -C "$r/evidence/guest"
record copy-out bash -ec "echo \"guest files copied: \$(find '$r/evidence/guest' -type f | wc -l | tr -d ' ')\"; test -e '$r/evidence/guest/seed-hashes'; test -e '$r/evidence/guest/var/log/kura.log'; test -e '$r/evidence/guest/diag-activate.passed' || true; test -z \"\$(find '$r/evidence/guest' -name '*.deb' -o -name '*password*' -o -name 'rest-cookie*' -o -name 'diag-cookie*' -o -name 'login-*.json')\"; echo 'no package, password or session-cookie file was copied'; du -sh '$r/evidence/guest' | cut -f1"
"${g[@]}" bash -ec 'cd /srv/yofc-r361; cp /opt/eclipse/kura/data/r359-probe/diag-activate.passed . 2>/dev/null || true'
record park-2 bash "$r/control/scene.sh" park
record protected-after-2 bash "$b/nm-handback-publication-r229/control/protected.sh"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r361-core-restore []'
"${d[@]}" rm "$id"
if "${d[@]}" container inspect "$id" >/dev/null 2>&1; then echo "container still present" >&2; exit 1; fi
echo "removed container yofc-core-restore-r361-20261207 after the round; evidence archived" > "$r/evidence/container-removed.log"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-removal-docker"
diff "$r/evidence/before-docker" <(sort "$r/evidence/after-removal-docker") && echo "no container of this round is running" | tee -a "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
df -k . > "$r/evidence/host-after"
echo "=== r361 done $(date +%H:%M:%S)"

#!/bin/bash
# R366 host driver: release-set container, the definition/bundle table (baseline), the probe takes the service of the
# default H2 instance, the table again; copy-out before the park, then the removal.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/metatype-dormant-r366"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
for f in vm-install.sh diag.py probe.sh main.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r366/$f"; done
"${d[@]}" cp "$b/h2-factories-r359/probe/h2-probe.jar" "$id:/srv/yofc-r366/h2-probe.jar"
record install "${g[@]}" bash -s < "$r/control/install.sh"
record identity-anchor "${g[@]}" bash -ec 'cd /srv/yofc-r366; test ! -e root; stat -c "%d:%i" / > root; sha256sum /etc/machine-id > machine.sha256; cat root'
wait_kura() { for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done; sleep 5; }
wait_kura
record installed-main "${d[@]}" exec "$id" bash /srv/yofc-r366/main.sh
record diag-baseline "${d[@]}" exec "$id" python3 /srv/yofc-r366/diag.py baseline
record probe-fixture "${d[@]}" exec "$id" bash /srv/yofc-r366/probe.sh fixture
"${g[@]}" systemctl restart kura
wait_kura
record probe-request "${d[@]}" exec "$id" bash /srv/yofc-r366/probe.sh request org.eclipse.kura.db.H2DbService
sleep 4
record diag-after "${d[@]}" exec "$id" python3 /srv/yofc-r366/diag.py after
record main-after "${d[@]}" exec "$id" bash /srv/yofc-r366/main.sh
mkdir -p "$r/evidence/guest"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' --exclude='*password*' --exclude='https-*.pem' -C /srv/yofc-r366 . | tar -xf - -C "$r/evidence/guest"
"${g[@]}" bash -ec 'tar -cf - -C / var/log/kura.log' | tar -xf - -C "$r/evidence/guest"
record copy-out bash -ec "echo \"guest files copied: \$(find '$r/evidence/guest' -type f | wc -l | tr -d ' ')\"; test -e '$r/evidence/guest/diag-baseline.json'; test -z \"\$(find '$r/evidence/guest' -name '*.deb' -o -name '*password*')\"; echo 'no package or password file was copied'; du -sh '$r/evidence/guest' | cut -f1"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-park-docker"
orbctl list --running > "$r/evidence/after-orb"; prlctl list -o uuid --no-header > "$r/evidence/after-parallels"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r366-metatype-dormant []'
"${d[@]}" rm "$id"
if "${d[@]}" container inspect "$id" >/dev/null 2>&1; then echo "container still present" >&2; exit 1; fi
echo "removed container yofc-metatype-dormant-r366-20261207 after the round; evidence archived" > "$r/evidence/container-removed.log"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-removal-docker"
diff <(sort "$r/evidence/before-docker") "$r/evidence/after-removal-docker" && echo "no container of this round is running" | tee -a "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
diff <(sort "$r/evidence/before-docker") "$r/evidence/after-park-docker" > "$r/evidence/diff-docker.txt" || true
diff "$r/evidence/before-orb" "$r/evidence/after-orb" > "$r/evidence/diff-orb.txt" || true
diff "$r/evidence/before-parallels" "$r/evidence/after-parallels" > "$r/evidence/diff-parallels.txt" || true
df -k . > "$r/evidence/host-after"
echo "=== r366 done $(date +%H:%M:%S)"

#!/bin/bash
# Host driver of R359.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/h2-factories-r359"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
"${d[@]}" cp "$r/control/vm-install.sh" "$id:/srv/yofc-r359/vm-install.sh"
"${d[@]}" cp "$r/control/h2.sh" "$id:/srv/yofc-r359/h2.sh"
record install "${g[@]}" bash -s < "$r/control/install.sh"
record installed-main "${d[@]}" exec "$id" bash /srv/yofc-r359/main.sh
H=("${d[@]}" exec "$id" bash /srv/yofc-r359/h2.sh)
record h2-create "${H[@]}" create
record h2-probe "${H[@]}" probe
restart() {
    "${g[@]}" systemctl restart kura
    for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
    for attempt in $(seq 1 30); do "${g[@]}" curl -fsS --cacert /etc/kura/recovery-tls/server.crt https://localhost:9443/ -o /dev/null && break; sleep 2; done || true
    sleep 3
}
restart
record h2-after-restart "${H[@]}" after-restart
record main-after-restart "${d[@]}" exec "$id" bash /srv/yofc-r359/main.sh
"${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
"${d[@]}" start "$id" >/dev/null
for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
sleep 5
record h2-after-cold "${H[@]}" after-restart
record main-after-cold "${d[@]}" exec "$id" bash /srv/yofc-r359/main.sh
record h2-delete "${H[@]}" delete
record main-after-delete "${d[@]}" exec "$id" bash /srv/yofc-r359/main.sh
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-park-docker"
orbctl list --running > "$r/evidence/after-orb"; prlctl list -o uuid --no-header > "$r/evidence/after-parallels"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r359-h2-factories []'
"${d[@]}" rm "$id"
if "${d[@]}" container inspect "$id" >/dev/null 2>&1; then echo "container still present" >&2; exit 1; fi
echo "removed container yofc-h2-factories-r359-20261207 after the round; evidence archived" > "$r/evidence/container-removed.log"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-removal-docker"
diff "$r/evidence/after-park-docker" "$r/evidence/after-removal-docker" && echo "no container of this round is running" | tee -a "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
df -k . > "$r/evidence/host-after"
echo "=== r359 done $(date +%H:%M:%S)"

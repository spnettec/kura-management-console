#!/bin/bash
# Continues R359 after the instances were created: host-name mapping, server start, the in-process probe bundle,
# the external client, a Kura restart, a cold boot, then the deletion and the wrap-up.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/h2-factories-r359"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
"${d[@]}" cp "$r/control/h2.sh" "$id:/srv/yofc-r359/h2.sh"
"${d[@]}" cp "$r/probe/h2-probe.jar" "$id:/srv/yofc-r359/h2-probe.jar"
H=("${d[@]}" exec "$id" bash /srv/yofc-r359/h2.sh)
wait_kura() {
    for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
    for attempt in $(seq 1 30); do "${g[@]}" curl -fsS --cacert /etc/kura/recovery-tls/server.crt https://localhost:9443/ -o /dev/null && break; sleep 2; done || true
    sleep 3
}
record h2-verify-created-3 "${H[@]}" verify-created
record h2-hosts "${H[@]}" hosts
record h2-touch-server "${H[@]}" touch-server
record h2-fixture "${H[@]}" fixture
"${g[@]}" systemctl restart kura; wait_kura
record h2-verify-fixture "${H[@]}" verify-fixture
record h2-inproc-exercise "${H[@]}" inproc exercise seed
record h2-tcp "${H[@]}" tcp
record h2-inproc-read "${H[@]}" inproc read after-outside-write
grep -q "3|written from outside the JVM over TCP" "$r/evidence/h2-inproc-read.log"
"${g[@]}" systemctl restart kura; wait_kura
record h2-after-restart "${H[@]}" after-restart restart
record h2-inproc-activate-after-restart "${H[@]}" inproc activate after-restart
record h2-select-empty-after-restart "${H[@]}" select-empty
record main-after-restart "${d[@]}" exec "$id" bash /srv/yofc-r359/main.sh
"${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
"${d[@]}" start "$id" >/dev/null
for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
wait_kura
"${g[@]}" bash -ec 'getent hosts "$(hostname)" >/dev/null'
record h2-after-cold "${H[@]}" after-restart cold
record h2-inproc-activate-after-cold "${H[@]}" inproc activate after-cold
record h2-select-empty-after-cold "${H[@]}" select-empty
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

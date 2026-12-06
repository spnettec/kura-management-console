#!/bin/bash
# The cold-boot part and the wrap-up of R359. Docker rewrites /etc/hosts on every container start, so the
# host-name mapping of the fixture is applied again and the server instance is touched once more.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/h2-factories-r359"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
H=("${d[@]}" exec "$id" bash /srv/yofc-r359/h2.sh)
record cold-boot-check "${g[@]}" bash -ec 'printf "boot id (host, unchanged by a container restart): "; cat /proc/sys/kernel/random/boot_id; echo "hosts after the restart:"; cat /etc/hosts | tail -3; echo "host name resolvable before the fixture adds it again: $(getent hosts "$(hostname)" >/dev/null && echo yes || echo no)"'
record h2-hosts-after-cold "${H[@]}" hosts
record h2-touch-server-after-cold "${H[@]}" touch-server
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

#!/bin/bash
# R390b host driver, continuation (run2.sh): the container of the first run after the diagnostic probe (the driver stopped on
# a typo of its own: `record putfw hog-remove` for `putfw hog-remove`; nothing in the guest was affected), from the removal of
# the probe's firewall row on. The hog had already been stopped by then (hog-started.log).
set -euo pipefail
umask 077
b=.management-restart-20261201; r="$b/kura-restart-r390b"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
M=("${d[@]}" exec "$id" bash /srv/yofc-r390b/main.sh)
R=("${d[@]}" exec "$id" python3 /srv/yofc-r390b/read.py)
K=("${d[@]}" exec "$id" bash /srv/yofc-r390b/kura-id.sh)
putfw() { record "putfw-$1" "${d[@]}" exec "$id" python3 /srv/yofc-r390b/putfw.py "$@"; }
wait_kura() { for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done; sleep 20; }
putfw hog-remove 5450 remove
record kura-id-hog-removed "${K[@]}"
wait_kura
record read-after-hog "${R[@]}" after-hog ACNGDW
record jvm-files "${g[@]}" bash -c 'ls -la /opt/eclipse/kura/log/ 2>&1 | head -20; echo "--- heap dumps or JVM error files anywhere under /opt/eclipse/kura:"; find /opt/eclipse/kura -name "*.hprof" -o -name "kura-error.log" -o -name "hs_err_pid*" 2>/dev/null | head; echo "--- journal lines about the kura unit (this container life):"; journalctl --no-pager -o short-precise 2>/dev/null | grep -E "kura.service|kura\[|Watchdog|oom|Killed|Main process exited|Scheduled restart" | cut -c1-220 | tail -20'
"${g[@]}" bash -c 'journalctl --no-pager -o short-precise > /srv/yofc-r390b/journal.txt; wc -l /srv/yofc-r390b/journal.txt' | tee "$r/evidence/journal-lines.txt"
mkdir -p "$r/evidence/guest"
"${d[@]}" cp "$id:/var/log/kura.log" "$r/evidence/kura.log"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' --exclude='*password*' --exclude='https-*.pem' -C /srv/yofc-r390b . | tar -xf - -C "$r/evidence/guest"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r390b-kura-restart []'
"${d[@]}" rm "$id"
echo "removed container yofc-kura-restart-r390b-20261208 after the round; evidence archived" > "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
df -k . > "$r/evidence/host-after"
echo "=== r390b done $(date +%H:%M:%S)"


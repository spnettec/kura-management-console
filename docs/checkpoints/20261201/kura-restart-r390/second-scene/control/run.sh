#!/bin/bash
# R390b host driver: the second reproduction of the unexplained Kura restart of R380 attempt 2. Same release set as
# R390, but after a cold boot (attempt 2 had cold boots before its baseline update), with both orders (update -> 12 s ->
# link, and link -> 12 s -> update), 16 cycles, container-level memory counters on every reading, the JVM's command line
# on record, and one diagnostic probe under memory pressure to learn what an OOM kill of Kura looks like in exactly
# these readings (the pressure is synthetic and is reported as such; it is not a claim about attempt 2). The hog is
# 900 MB excluded from the OOM killer (OOMScoreAdjust=-1000), so the container limit can only be met by killing Kura.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/kura-restart-r390b"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
for f in vm-install.sh main.sh read.py kura-id.sh putfw.py veth.sh veth-up.sh veth-down.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r390b/$f"; done
record install "${g[@]}" bash -s < "$r/control/install.sh"
record identity-anchor "${g[@]}" bash -ec 'cd /srv/yofc-r390b; test ! -e root; stat -c "%d:%i" / > root; cat root'
"${g[@]}" stat -c %d / > "$r/evidence/guest-root-device"
M=("${d[@]}" exec "$id" bash /srv/yofc-r390b/main.sh)
R=("${d[@]}" exec "$id" python3 /srv/yofc-r390b/read.py)
K=("${d[@]}" exec "$id" bash /srv/yofc-r390b/kura-id.sh)
C=("${d[@]}" exec "$id" bash /srv/yofc-r390b/veth.sh)
U=("${d[@]}" exec "$id" bash /srv/yofc-r390b/veth-up.sh)
D=("${d[@]}" exec "$id" bash /srv/yofc-r390b/veth-down.sh)
putfw() { record "putfw-$1" "${d[@]}" exec "$id" python3 /srv/yofc-r390b/putfw.py "$@"; }
wait_kura() { for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done; sleep 20; }
cold() {
    "${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
    for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
    test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
    "${d[@]}" start "$id" >/dev/null
    for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
    wait_kura
}
wait_kura
record installed-main "${M[@]}"
record read-install-boot "${R[@]}" install-boot ACNGDW
record jvm-args "${g[@]}" bash -c 'p=$(systemctl show -p MainPID --value kura); echo "pid $p"; ps -o rss=,args= -p "$p" | cut -c1-1500; echo; echo "limits of the kura unit:"; systemctl show -p MemoryMax -p MemoryHigh -p MemoryCurrent -p TasksMax kura'
cold
record kura-id-after-cold "${K[@]}"
port=5400
for cycle in $(seq 1 16); do
    if (( cycle % 2 )); then
        putfw "c$cycle-add" "$port" add; sleep 12
        record "veth-c$cycle" "${C[@]}"
    else
        record "link-up-c$cycle" "${U[@]}"; sleep 12
        putfw "c$cycle-add" "$port" add; sleep 5
        record "kura-id-link-c$cycle" "${K[@]}"
        record "link-down-c$cycle" "${D[@]}"
    fi
    record "kura-id-c$cycle" "${K[@]}"
    sleep 15
    putfw "c$cycle-remove" "$port" remove
    port=$((port + 1))
done
record read-final "${R[@]}" final ACNGDW
record kura-id-final "${K[@]}"
# ---- diagnostic probe under synthetic memory pressure: what do these readings show when Kura is killed for memory?
"${g[@]}" bash -ec 'systemd-run --unit=r390b-hog --quiet -p MemoryMax=980M -p OOMScoreAdjust=-1000 python3 -c "import time; a=bytearray(900*1024*1024); a[::4096]=b\"x\"*len(a[::4096]); time.sleep(600)"; sleep 6; systemctl is-active r390b-hog.service' | tee "$r/evidence/hog-started.log"
record kura-id-hog "${K[@]}"
putfw hog-add 5450 add; sleep 12
record veth-hog "${C[@]}"
record kura-id-after-hog "${K[@]}"
sleep 20
record kura-id-after-hog-2 "${K[@]}"
"${g[@]}" bash -ec 'systemctl stop r390b-hog.service; systemctl is-active r390b-hog.service || true' | tee -a "$r/evidence/hog-started.log"
record putfw hog-remove 5450 remove
record kura-id-hog-removed "${K[@]}"
wait_kura
record read-after-hog "${R[@]}" after-hog ACNGDW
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

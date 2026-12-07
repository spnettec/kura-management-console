#!/bin/bash
# R390 host driver: reproduce the one Kura restart nobody explained (R380 attempt 2: Kura started a new Equinox container
# 12 s after the baseline firewall update, the moment a veth pair appeared; no shutdown in kura.log). The release set
# (Core 1a23894, Networking 3b40be2, Agent 23508ca, GWT, Deployment, Wires) on a fresh container; then cycles of
# firewall update -> 12 s (and shorter/longer waits) -> veth pair up with the peer's probes -> pair down -> update removed.
# Every step reads Kura's unit identity, the cgroup's memory counters and the OOM counter of the container.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/kura-restart-r390"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
for f in vm-install.sh main.sh read.py kura-id.sh putfw.py veth.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r390/$f"; done
record install "${g[@]}" bash -s < "$r/control/install.sh"
record identity-anchor "${g[@]}" bash -ec 'cd /srv/yofc-r390; test ! -e root; stat -c "%d:%i" / > root; cat root'
"${g[@]}" stat -c %d / > "$r/evidence/guest-root-device"
M=("${d[@]}" exec "$id" bash /srv/yofc-r390/main.sh)
R=("${d[@]}" exec "$id" python3 /srv/yofc-r390/read.py)
K=("${d[@]}" exec "$id" bash /srv/yofc-r390/kura-id.sh)
C=("${d[@]}" exec "$id" bash /srv/yofc-r390/veth.sh)
putfw() { record "putfw-$1" "${d[@]}" exec "$id" python3 /srv/yofc-r390/putfw.py "$@"; }
wait_kura() { for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done; sleep 20; }
wait_kura
record installed-main "${M[@]}"
record read-install-boot "${R[@]}" install-boot ACNGDW
record kura-id-0 "${K[@]}"
port=5390
for cycle in 1 2 3 4 5 6 7 8; do
    case $cycle in 1|5) delay=12;; 2|6) delay=6;; 3|7) delay=3;; 4|8) delay=20;; esac
    putfw "c$cycle-add" "$port" add
    sleep "$delay"
    record "veth-c$cycle" "${C[@]}"
    record "kura-id-c$cycle" "${K[@]}"
    sleep 20
    putfw "c$cycle-remove" "$port" remove
    port=$((port + 1))
done
record read-final "${R[@]}" final ACNGDW
record kura-id-final "${K[@]}"
"${g[@]}" bash -c 'journalctl --no-pager -o short-precise > /srv/yofc-r390/journal.txt; wc -l /srv/yofc-r390/journal.txt' | tee "$r/evidence/journal-lines.txt"
mkdir -p "$r/evidence/guest"
"${d[@]}" cp "$id:/var/log/kura.log" "$r/evidence/kura.log"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' --exclude='*password*' --exclude='https-*.pem' -C /srv/yofc-r390 . | tar -xf - -C "$r/evidence/guest"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r390-kura-restart []'
"${d[@]}" rm "$id"
echo "removed container yofc-kura-restart-r390-20261208 after the round; evidence archived" > "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
df -k . > "$r/evidence/host-after"
echo "=== r390 done $(date +%H:%M:%S)"


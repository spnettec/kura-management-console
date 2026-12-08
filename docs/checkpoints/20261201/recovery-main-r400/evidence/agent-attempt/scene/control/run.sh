#!/bin/bash
# R400 host driver: the recovery-main rough edge on the release set with the Agent fc703d5 (fresh container).
# On the fresh installation every recovery-main request of the Agent is FORBIDDEN and the socket unit is untouched;
# a raw request (what the released Agent did) still fails the unit; with the launch directory present the Agent's read
# reaches Kura and gets Kura's own FORBIDDEN.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/recovery-main-verify-r400"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
for f in vm-install.sh core.sh main.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r400/$f"; done
record install "${g[@]}" bash -s < "$r/control/install.sh"
record identity-anchor "${g[@]}" bash -ec 'cd /srv/yofc-r400; test ! -e root; stat -c "%d:%i" / > root; sha256sum /etc/machine-id > machine.sha256; cat root'
C=("${d[@]}" exec "$id" bash /srv/yofc-r400/core.sh)
wait_kura() { for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done; sleep 3; }
wait_kura
record installed-main "${g[@]}" bash /srv/yofc-r400/main.sh
record baseline "${C[@]}" baseline
record fresh-status "${C[@]}" fresh-status
record recovery-main-fresh "${C[@]}" recovery-main-fresh
record recovery-main-control "${C[@]}" recovery-main-control
record recovery-main-present "${C[@]}" recovery-main-present
record final-state "${C[@]}" final-state
mkdir -p "$r/evidence/guest"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' --exclude='./*.deb.sha256' -C /srv/yofc-r400 . | tar -xf - -C "$r/evidence/guest"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r400-recovery-main []'
"${d[@]}" rm "$id"
echo "removed container yofc-recovery-main-verify-r400-20261208 after the round; evidence archived" > "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
df -k . > "$r/evidence/host-after"
echo "=== r400 done $(date +%H:%M:%S)"

#!/bin/bash
# R392 host driver, continuation 2 (run3.sh): run2 stopped at recovery-after-core-reinstall on a slip of its own
# (the comparison read the empty JSON of the first run's refused staging); the readings of that phase were taken by
# hand (evidence/after-core-reinstall-readings.log). From the Agent reading after the Core reinstall on.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/recovery-input-r392"
d=(docker --context orbstack)
record() { "$r/control/record.sh" "$@"; }
id=$(cat "$r/evidence/id")
g=("${d[@]}" exec -i "$id")
C=("${d[@]}" exec "$id" bash /srv/yofc-r392/core.sh)
M=("${d[@]}" exec "$id" bash /srv/yofc-r392/main.sh)
wait_kura() { for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done; sleep 3; }
cold() {
    "${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
    for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
    test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
    "${d[@]}" start "$id" >/dev/null
    for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura-management-agent-v2 2>/dev/null && break; sleep 2; done
    if "${g[@]}" systemctl cat kura.service >/dev/null 2>&1; then for attempt in $(seq 1 90); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done || true; fi
    sleep 5
}
record agent-after-core-reinstall "${C[@]}" agent-after
# R374: Networking package maintenance is refused on a boot with another root device number; boot until it pairs again
tries=0
while test "$tries" -lt 8 && test "$("${g[@]}" stat -c %d /)" != "$(cat "$r/evidence/guest-root-device")"; do tries=$((tries + 1)); cold; done
wait_kura
record paired-again "${g[@]}" bash -ec "echo \"tries $tries; root device now \$(stat -c %d /), install boot \$(cut -d: -f1 /srv/yofc-r392/root); kura \$(systemctl is-active kura)\"; test \"\$(stat -c %d /)\" = \"\$(cut -d: -f1 /srv/yofc-r392/root)\""
record reinstall-siblings "${C[@]}" reinstall-siblings
wait_kura
record main-after-siblings "${M[@]}"
record recovery-after-siblings "${C[@]}" recovery-after
record identity-after "${C[@]}" identity
record agent-after "${C[@]}" agent-after
record final-state "${g[@]}" bash -ec 'dpkg-query -W -f="\${Package} \${db:Status-Status} \${Version}\n" kura-core kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires; test -z "$(dpkg --audit)"; echo "audit empty"; cd /srv/yofc-r392; sha256sum -c machine.sha256; echo "Root $(cat root) now $(stat -c "%d:%i" /)"'
mkdir -p "$r/evidence/guest"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' --exclude='*password*' --exclude='https-*.pem' -C /srv/yofc-r392 . | tar -xf - -C "$r/evidence/guest"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r392-recovery-input []'
"${d[@]}" rm "$id"
echo "removed container yofc-recovery-input-r392-20261208 after the round; evidence archived" > "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
df -k . > "$r/evidence/host-after"
echo "=== r392 done $(date +%H:%M:%S)"



#!/bin/bash
# R396 host driver: with the final Core for the recovery input path (kura 995be9ce0b: the input service owns its state
# directory, an un-granted request is FORBIDDEN, the recovery-main unit is as released), the staged recovery input path
# on the release set:
# the Agent's read on the fresh install, the administrator's grant and the Agent's staging, the administrator's own
# staging, then the maintenance path.
# (was R392:) a formally staged recovery input (the factory snapshot, staged once through the installed Root
# controller) across Core remove -> cold boot -> purge -> cold boot -> reinstall, then the sibling reinstall. The path
# was evidenced before the release tag on originals that are no longer on this machine (#3); this is the release set.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/recovery-input-verify-r396"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
for f in vm-install.sh core.sh main.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r396/$f"; done
record install "${g[@]}" bash -s < "$r/control/install.sh"
record identity-anchor "${g[@]}" bash -ec 'cd /srv/yofc-r396; test ! -e root; stat -c "%d:%i" / > root; sha256sum /etc/machine-id > machine.sha256; cat root'
"${g[@]}" stat -c %d / > "$r/evidence/guest-root-device"
C=("${d[@]}" exec "$id" bash /srv/yofc-r396/core.sh)
M=("${d[@]}" exec "$id" bash /srv/yofc-r396/main.sh)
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
record installed-main "${M[@]}"
record baseline "${C[@]}" baseline
record fresh-status "${C[@]}" fresh-status
record binding "${C[@]}" binding
record stage-recovery "${C[@]}" stage-recovery
record stage-recovery-root "${C[@]}" stage-recovery-root
record remove-dependencies "${C[@]}" remove-dependencies
record kura-state-after-dependency-removal "${g[@]}" bash -ec 'systemctl show -p ActiveState -p SubState -p Result -p MainPID -p NRestarts -p ExecMainExitTimestamp -p ExecMainStatus kura | paste -sd" "; echo "the four packages: $(dpkg-query -W -f="\${Package} \${db:Status-Status}" kura-networking kura-management-ui kura-deployment kura-wires | paste -sd" ")"'
record start-kura-after-dependency-removal "${g[@]}" bash -ec 'systemctl start kura; for attempt in $(seq 1 90); do systemctl is-active --quiet kura && break; sleep 2; done; systemctl show -p ActiveState -p MainPID kura | paste -sd" "; test "$(systemctl is-active kura)" = active'
wait_kura
record main-after-dependency-removal "${M[@]}"
record remove-core "${C[@]}" remove-core
cold
record cold-removed "${C[@]}" cold-removed
record purge-core "${C[@]}" purge-core
cold
record cold-purged "${C[@]}" cold-purged
record reinstall-core "${C[@]}" reinstall-core
wait_kura
record main-after-core-reinstall "${M[@]}"
record recovery-after-core-reinstall "${C[@]}" recovery-after
record agent-after-core-reinstall "${C[@]}" agent-after
# R374: Networking package maintenance is refused on a boot with another root device number; boot until it pairs again
tries=0
while test "$tries" -lt 8 && test "$("${g[@]}" stat -c %d /)" != "$(cat "$r/evidence/guest-root-device")"; do tries=$((tries + 1)); cold; done
wait_kura
record paired-again "${g[@]}" bash -ec "echo \"tries $tries; root device now \$(stat -c %d /), install boot \$(cut -d: -f1 /srv/yofc-r396/root); kura \$(systemctl is-active kura)\"; test \"\$(stat -c %d /)\" = \"\$(cut -d: -f1 /srv/yofc-r396/root)\""
record reinstall-siblings "${C[@]}" reinstall-siblings
wait_kura
record main-after-siblings "${M[@]}"
record recovery-after-siblings "${C[@]}" recovery-after
record identity-after "${C[@]}" identity
record agent-after "${C[@]}" agent-after
record final-state "${g[@]}" bash -ec 'dpkg-query -W -f="\${Package} \${db:Status-Status} \${Version}\n" kura-core kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires; test -z "$(dpkg --audit)"; echo "audit empty"; cd /srv/yofc-r396; sha256sum -c machine.sha256; echo "Root $(cat root) now $(stat -c "%d:%i" /)"'
mkdir -p "$r/evidence/guest"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' --exclude='*password*' --exclude='https-*.pem' -C /srv/yofc-r396 . | tar -xf - -C "$r/evidence/guest"
record recovery-main-observe "${C[@]}" recovery-main-observe
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r396-recovery-input []'
"${d[@]}" rm "$id"
echo "removed container yofc-recovery-input-verify-r396-20261208 after the round; evidence archived" > "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
df -k . > "$r/evidence/host-after"
echo "=== r396 done $(date +%H:%M:%S)"

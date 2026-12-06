#!/bin/bash
# R362 continuation: the unpack itself is done (unpack-core: dpkg exit 0; my reading of the seeded files under the
# install tree was wrong, they are in the upgrade copy and the detached old home). Read the unpacked state, then the
# cold boot, the configure, the read-backs and a second cold boot. The guest evidence is copied out BEFORE the park.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/core-unpacked-r362"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
"${d[@]}" cp "$r/control/core.sh" "$id:/srv/yofc-r362/core.sh"
C=("${d[@]}" exec "$id" bash /srv/yofc-r362/core.sh)
M=("${d[@]}" exec "$id" bash /srv/yofc-r362/main.sh)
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
record unpacked-state-2 "${C[@]}" unpacked-state
cold
record cold-unpacked "${C[@]}" cold-unpacked
record configure-core "${C[@]}" configure-core
wait_kura
record main-after-configure "${M[@]}" || echo "Main check after the configure failed (recorded)"
record readback "${C[@]}" readback
record agent-after "${C[@]}" agent-after
record final-state "${g[@]}" bash -ec 'dpkg-query -W -f="\${Package} \${db:Status-Status} \${Version}\n" kura-core kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires; test -z "$(dpkg --audit)"; echo audit-end; printf "Registry="; paste -sd, /opt/eclipse/kura/framework/sibling-install-order; echo; cat /srv/yofc-r362/root; stat -c "Root %d:%i" /; sha256sum /etc/machine-id /etc/kura/credentials/kura_encryption_key; ls /opt/eclipse/kura/user/snapshots; test ! -e /opt/eclipse/.kura-preserve && echo "no upgrade recovery copy"'
cold
record main-after-cold "${M[@]}"
record readback-cold "${C[@]}" readback-cold
record agent-after-cold "${C[@]}" agent-after-cold
mkdir -p "$r/evidence/guest"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' --exclude='*password*' --exclude='login-input-*' --exclude='login-*.json' --exclude='xsrf-*' --exclude='rest-cookie*' --exclude='https-*.pem' -C /srv/yofc-r362 . | tar -xf - -C "$r/evidence/guest"
"${g[@]}" bash -ec 'tar -cf - /var/log/kura_core_install_*.log' | tar -xf - -C "$r/evidence/guest"
"${g[@]}" bash -ec 'tar -cf - -C / var/log/kura.log' | tar -xf - -C "$r/evidence/guest"
record copy-out bash -ec "echo \"guest files copied: \$(find '$r/evidence/guest' -type f | wc -l | tr -d ' ')\"; test -e '$r/evidence/guest/seed-hashes.while-running'; test -e '$r/evidence/guest/var/log/kura.log'; test -z \"\$(find '$r/evidence/guest' -name '*.deb' -o -name '*password*' -o -name 'rest-cookie*' -o -name 'rest-xsrf*' -o -name 'login-*.json' -o -name 'xsrf-*')\"; echo 'no package, password or session-cookie file was copied'; du -sh '$r/evidence/guest' | cut -f1"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-park-docker"
orbctl list --running > "$r/evidence/after-orb"; prlctl list -o uuid --no-header > "$r/evidence/after-parallels"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r362-core-unpacked []'
"${d[@]}" rm "$id"
if "${d[@]}" container inspect "$id" >/dev/null 2>&1; then echo "container still present" >&2; exit 1; fi
echo "removed container yofc-core-unpacked-r362-20261207 after the round; evidence archived" > "$r/evidence/container-removed.log"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-removal-docker"
diff <(sort "$r/evidence/before-docker") "$r/evidence/after-removal-docker" && echo "no container of this round is running" | tee -a "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
diff <(sort "$r/evidence/before-docker") "$r/evidence/after-park-docker" > "$r/evidence/diff-docker.txt" || true
diff "$r/evidence/before-orb" "$r/evidence/after-orb" > "$r/evidence/diff-orb.txt" || true
diff "$r/evidence/before-parallels" "$r/evidence/after-parallels" > "$r/evidence/diff-parallels.txt" || true
df -k . > "$r/evidence/host-after"
echo "=== r362 done $(date +%H:%M:%S)"

#!/bin/bash
# R362 host driver: seed user data, Core dpkg --unpack over the installed package, one cold boot in the unpacked
# state, dpkg --configure, read back, one more cold boot. The guest evidence is copied out BEFORE the park.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/core-unpacked-r362"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
for f in vm-install.sh core.sh main.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r362/$f"; done
record install "${g[@]}" bash -s < "$r/control/install.sh"
record identity-anchor "${g[@]}" bash -ec 'cd /srv/yofc-r362; test ! -e root; stat -c "%d:%i" / > root; sha256sum /etc/machine-id > machine.sha256; cat root'
record installed-main "${d[@]}" exec "$id" bash /srv/yofc-r362/main.sh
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
record baseline "${C[@]}" baseline
record seed "${C[@]}" seed
record seeded "${C[@]}" seeded
record unpack-core "${C[@]}" unpack-core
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
record copy-out bash -ec "echo \"guest files copied: \$(find '$r/evidence/guest' -type f | wc -l | tr -d ' ')\"; test -e '$r/evidence/guest/seed-hashes'; test -e '$r/evidence/guest/var/log/kura.log'; test -z \"\$(find '$r/evidence/guest' -name '*.deb' -o -name '*password*' -o -name 'rest-cookie*' -o -name 'rest-xsrf*' -o -name 'login-*.json' -o -name 'xsrf-*')\"; echo 'no package, password or session-cookie file was copied'; du -sh '$r/evidence/guest' | cut -f1"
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

#!/bin/bash
# R361 continuation after the first `seeded` reading (my wrong expectation, kept in the record): the seed stands,
# the reading is repeated with the expectation the evidence supports, then the round proper and a final diagnostic.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/core-restore-r361"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
for f in core.sh diag.sh main.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r361/$f"; done
"${d[@]}" cp "$b/h2-factories-r359/probe/h2-probe.jar" "$id:/srv/yofc-r361/h2-probe.jar"
C=("${d[@]}" exec "$id" bash /srv/yofc-r361/core.sh)
D=("${d[@]}" exec "$id" bash /srv/yofc-r361/diag.sh)
M=("${d[@]}" exec "$id" bash /srv/yofc-r361/main.sh)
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
record seeded-2 "${C[@]}" seeded
record remove-dependencies "${C[@]}" remove-dependencies
record seeded-final "${C[@]}" seeded-final
record remove-core "${C[@]}" remove-core
cold
record cold-removed "${C[@]}" cold-removed
record reinstall-core "${C[@]}" reinstall-core
wait_kura
record main-after-core-reinstall "${M[@]}" || echo "Main check after the Core reinstall failed (recorded)"
record restored "${C[@]}" restored
record agent-after-core-reinstall "${C[@]}" agent-after
record reinstall-siblings "${C[@]}" reinstall-siblings
wait_kura
record main-after-siblings "${M[@]}"
record readback "${C[@]}" readback
record agent-after "${C[@]}" agent-after
record final-state "${g[@]}" bash -ec 'dpkg-query -W -f="\${Package} \${db:Status-Status} \${Version}\n" kura-core kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires; test -z "$(dpkg --audit)"; echo audit-end; printf "Registry="; paste -sd, /opt/eclipse/kura/framework/sibling-install-order; echo; cat /srv/yofc-r361/root; stat -c "Root %d:%i" /; sha256sum /etc/machine-id /etc/kura/credentials/kura_encryption_key; ls /opt/eclipse/kura/user/snapshots'
cold
record main-after-cold "${M[@]}"
record readback-cold "${C[@]}" readback-cold
record agent-after-cold "${C[@]}" agent-after-cold
# Diagnostic: why the seed's _update did not apply. Everything above this line is the round proper.
record diag-before "${D[@]}" before
record diag-fixture "${D[@]}" fixture
"${g[@]}" systemctl restart kura
wait_kura
record diag-request "${D[@]}" request
sleep 3
record diag-after "${D[@]}" after
record main-after-diag "${M[@]}" || echo "Main check after the diagnostic failed (recorded)"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-park-docker"
orbctl list --running > "$r/evidence/after-orb"; prlctl list -o uuid --no-header > "$r/evidence/after-parallels"
mkdir -p "$r/evidence/guest"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' --exclude='*password*' --exclude='login-input-*' --exclude='login-*.json' --exclude='xsrf-*' --exclude='rest-cookie*' --exclude='https-*.pem' --exclude='diag-cookie*' --exclude='diag-xsrf*' -C /srv/yofc-r361 . | tar -xf - -C "$r/evidence/guest"
"${g[@]}" bash -ec 'tar -cf - /var/log/kura_core_install_*.log' | tar -xf - -C "$r/evidence/guest"
"${g[@]}" bash -ec 'tar -cf - -C / var/log/kura.log' | tar -xf - -C "$r/evidence/guest"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r361-core-restore []'
"${d[@]}" rm "$id"
if "${d[@]}" container inspect "$id" >/dev/null 2>&1; then echo "container still present" >&2; exit 1; fi
echo "removed container yofc-core-restore-r361-20261207 after the round; evidence archived" > "$r/evidence/container-removed.log"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-removal-docker"
diff "$r/evidence/after-park-docker" "$r/evidence/after-removal-docker" && echo "no container of this round is running" | tee -a "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
df -k . > "$r/evidence/host-after"
echo "=== r361 done $(date +%H:%M:%S)"

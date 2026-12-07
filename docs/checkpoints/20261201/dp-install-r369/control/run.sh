#!/bin/bash
# R369 host driver: release-set container; the AB PLC deployment package uploaded, loaded, instantiated, uninstalled,
# a cold boot, installed again, the instances cleaned up; Main checks between; copy-out before the park, then removal.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/dp-install-r369"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
dp="$b/abplc-factory-r208/artifacts/versioned-successor/yofc-iot-apps-abplc_0.0.1-SNAPSHOT.dp"
test "$(shasum -a 256 "$dp" | cut -c1-64)" = e67d47fb8a58cc0fec469bd95cd8ecebb6ceb16f5dd3ce8355247c70fe4c1ecc
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
for f in vm-install.sh dp.py main.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r369/$f"; done
"${d[@]}" cp "$dp" "$id:/srv/yofc-r369/yofc-iot-apps-abplc_0.0.1-SNAPSHOT.dp"
record install "${g[@]}" bash -s < "$r/control/install.sh"
record identity-anchor "${g[@]}" bash -ec 'cd /srv/yofc-r369; test ! -e root; stat -c "%d:%i" / > root; sha256sum /etc/machine-id > machine.sha256; cat root; sha256sum yofc-iot-apps-abplc_0.0.1-SNAPSHOT.dp'
P() { "${d[@]}" exec "$id" python3 /srv/yofc-r369/dp.py "$1"; }
M=("${d[@]}" exec "$id" bash /srv/yofc-r369/main.sh)
wait_kura() { for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done; sleep 8; }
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
record dp-before "${P[@]}" before
record dp-install "${P[@]}" install
record main-after-install "${M[@]}"
record dp-instantiate "${P[@]}" instantiate
record main-after-instantiate "${M[@]}"
record dp-uninstall "${P[@]}" uninstall
record main-after-uninstall "${M[@]}"
cold
record dp-cold "${P[@]}" cold
record main-after-cold "${M[@]}"
record dp-reinstall "${P[@]}" reinstall
record main-after-reinstall "${M[@]}"
record dp-cleanup "${P[@]}" cleanup
record main-after-cleanup "${M[@]}"
mkdir -p "$r/evidence/guest"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' --exclude='./*.dp' --exclude='*password*' --exclude='https-*.pem' -C /srv/yofc-r369 . | tar -xf - -C "$r/evidence/guest"
"${g[@]}" bash -ec 'tar -cf - -C / var/log/kura.log' | tar -xf - -C "$r/evidence/guest"
record copy-out bash -ec "echo \"guest files copied: \$(find '$r/evidence/guest' -type f | wc -l | tr -d ' ')\"; test -z \"\$(find '$r/evidence/guest' -name '*.deb' -o -name '*.dp' -o -name '*password*')\"; echo 'no package, deployment package or password file was copied'; du -sh '$r/evidence/guest' | cut -f1"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-park-docker"
orbctl list --running > "$r/evidence/after-orb"; prlctl list -o uuid --no-header > "$r/evidence/after-parallels"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r369-dp-install []'
"${d[@]}" rm "$id"
if "${d[@]}" container inspect "$id" >/dev/null 2>&1; then echo "container still present" >&2; exit 1; fi
echo "removed container yofc-dp-install-r369-20261207 after the round; evidence archived" > "$r/evidence/container-removed.log"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-removal-docker"
diff <(sort "$r/evidence/before-docker") "$r/evidence/after-removal-docker" && echo "no container of this round is running" | tee -a "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
diff <(sort "$r/evidence/before-docker") "$r/evidence/after-park-docker" > "$r/evidence/diff-docker.txt" || true
diff "$r/evidence/before-orb" "$r/evidence/after-orb" > "$r/evidence/diff-orb.txt" || true
diff "$r/evidence/before-parallels" "$r/evidence/after-parallels" > "$r/evidence/diff-parallels.txt" || true
df -k . > "$r/evidence/host-after"
echo "=== r369 done $(date +%H:%M:%S)"

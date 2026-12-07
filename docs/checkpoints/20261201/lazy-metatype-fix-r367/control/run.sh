#!/bin/bash
# R367 host driver: release-set container; the definition table before; the Core package built from the fix commit
# installed in place; the table after; one cold boot; the table again. Copy-out before the park, then the removal.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/lazy-metatype-fix-r367"; fix="$b/lazy-metatype-r367"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
tracker=$(cat "$r/evidence/tracker-class.sha256"); deb="$fix/artifacts/kura_6.0.0+api2~git20261207011201.9896e3e-1_arm64.deb"
test "$(shasum -a 256 "$deb" | cut -c1-64)" = a2d7e11b31e03e2c9ddc89b431cf90b6374f40af5dcdc087ea0b3f92274b9d8a
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
for f in vm-install.sh diag.py upgrade.sh main.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r367/$f"; done
"${d[@]}" cp "$deb" "$id:/srv/yofc-r367/core-fixed.deb"
record install "${g[@]}" bash -s < "$r/control/install.sh"
record identity-anchor "${g[@]}" bash -ec 'cd /srv/yofc-r367; test ! -e root; stat -c "%d:%i" / > root; sha256sum /etc/machine-id > machine.sha256; cat root'
wait_kura() { for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done; sleep 5; }
cold() {
    "${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
    for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
    test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
    "${d[@]}" start "$id" >/dev/null
    for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
    wait_kura
}
wait_kura
record installed-main "${d[@]}" exec "$id" bash /srv/yofc-r367/main.sh
record diag-before "${d[@]}" exec "$id" python3 /srv/yofc-r367/diag.py baseline
record versions-before "${g[@]}" bash -ec 'dpkg-query -W -f="kura-core \${db:Status-Status} \${Version}\n" kura-core; sha256sum /etc/kura/credentials/kura_encryption_key /opt/eclipse/kura/user/snapshots/snapshot_*.xml > /srv/yofc-r367/before-hashes'
record upgrade "${g[@]}" bash -ec "cd /srv/yofc-r367; bash upgrade.sh $tracker"
wait_kura
record main-after-upgrade "${d[@]}" exec "$id" bash /srv/yofc-r367/main.sh
record diag-fixed "${d[@]}" exec "$id" python3 /srv/yofc-r367/diag.py fixed
record versions-after "${g[@]}" bash -ec 'dpkg-query -W -f="kura-core \${db:Status-Status} \${Version}\n" kura-core; test -z "$(dpkg --audit)"; echo audit-end; sha256sum /etc/kura/credentials/kura_encryption_key /opt/eclipse/kura/user/snapshots/snapshot_*.xml > /srv/yofc-r367/after-hashes; cmp /srv/yofc-r367/before-hashes /srv/yofc-r367/after-hashes && echo "the encryption key and the snapshots are unchanged by the upgrade"'
cold
record main-after-cold "${d[@]}" exec "$id" bash /srv/yofc-r367/main.sh
record diag-after-cold "${d[@]}" exec "$id" python3 /srv/yofc-r367/diag.py fixed-cold
mkdir -p "$r/evidence/guest"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' --exclude='*password*' --exclude='https-*.pem' -C /srv/yofc-r367 . | tar -xf - -C "$r/evidence/guest"
"${g[@]}" bash -ec 'tar -cf - -C / var/log/kura.log var/log/dpkg.log' | tar -xf - -C "$r/evidence/guest"
"${g[@]}" bash -ec 'tar -cf - /var/log/kura_core_install_*.log' | tar -xf - -C "$r/evidence/guest"
record copy-out bash -ec "echo \"guest files copied: \$(find '$r/evidence/guest' -type f | wc -l | tr -d ' ')\"; test -e '$r/evidence/guest/diag-before.json'; test -z \"\$(find '$r/evidence/guest' -name '*.deb' -o -name '*password*')\"; echo 'no package or password file was copied'; du -sh '$r/evidence/guest' | cut -f1"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-park-docker"
orbctl list --running > "$r/evidence/after-orb"; prlctl list -o uuid --no-header > "$r/evidence/after-parallels"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r367-lazy-metatype-fix []'
"${d[@]}" rm "$id"
if "${d[@]}" container inspect "$id" >/dev/null 2>&1; then echo "container still present" >&2; exit 1; fi
echo "removed container yofc-lazy-metatype-fix-r367-20261207 after the round; evidence archived" > "$r/evidence/container-removed.log"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-removal-docker"
diff <(sort "$r/evidence/before-docker") "$r/evidence/after-removal-docker" && echo "no container of this round is running" | tee -a "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
diff <(sort "$r/evidence/before-docker") "$r/evidence/after-park-docker" > "$r/evidence/diff-docker.txt" || true
diff "$r/evidence/before-orb" "$r/evidence/after-orb" > "$r/evidence/diff-orb.txt" || true
diff "$r/evidence/before-parallels" "$r/evidence/after-parallels" > "$r/evidence/diff-parallels.txt" || true
df -k . > "$r/evidence/host-after"
echo "=== r367 done $(date +%H:%M:%S)"

#!/bin/bash
# Collect the guest lists, park and remove the container, and prove nothing else changed.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
r=.management-restart-20261201/component-install-interrupt-r355; b=.management-restart-20261201
d=(docker --context orbstack); id=$(cat "$r/evidence/id")
record() { "$r/control/record.sh" "$@"; }
name=yofc-component-install-interrupt-r355-20261207
copy() { # work-dir-relative source, guest evidence directory, file name in the evidence directory
    "${d[@]}" cp "$id:/srv/yofc-r355/$1" "$r/evidence/guest/$2/$3" 2>/dev/null || true
}
for w in kura-management-ui kura-position kura-deployment kura-deployment-r3 kura-wires kura-wires-r2; do
    mkdir -p "$r/evidence/guest/$w"
    for f in seed.payload installed-registry other-siblings seed.retained dbus.before-i dbus.cold-i dbus.before-u dbus.cold-u; do
        copy "$w/$f" "$w" "$f"
    done
    for f in seed.payload on-disk.payload cold.payload configured.payload interrupt.dpkg resume.dpkg seed.retained; do
        copy "$w/i/$f" "$w" "i-$f"
    done
    for f in seed.payload unpacked.payload cold.payload configured.payload downgraded.payload unpack.dpkg configure.dpkg upgrade.dpkg downgrade.dpkg baseline.registry; do
        copy "$w/u/$f" "$w" "u-$f"
    done
done
for w in kura-management-ui kura-position kura-deployment-r3; do
    if cmp -s "$r/evidence/guest/$w/dbus.before-i" "$r/evidence/guest/$w/dbus.cold-i"; then echo "no cold boot in $w round A" >&2; exit 3; fi
done
for w in kura-management-ui kura-position kura-deployment kura-wires-r2; do
    if cmp -s "$r/evidence/guest/$w/dbus.before-u" "$r/evidence/guest/$w/dbus.cold-u"; then echo "no cold boot in $w round B" >&2; exit 3; fi
done
echo "D-Bus ids changed across every recorded cold boot (guest copies)"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-park-docker"
orbctl list --running > "$r/evidence/after-orb"; prlctl list -o uuid --no-header > "$r/evidence/after-parallels"
diff <(grep -v "$name" "$r/evidence/before-docker" | sort) "$r/evidence/after-park-docker" > "$r/evidence/diff-docker.txt" || true
diff "$r/evidence/before-orb" "$r/evidence/after-orb" > "$r/evidence/diff-orb.txt" || true
diff "$r/evidence/before-parallels" "$r/evidence/after-parallels" > "$r/evidence/diff-parallels.txt" || true
for n in docker orb parallels; do echo "diff-$n lines=$(wc -l < "$r/evidence/diff-$n.txt" | tr -d ' ')"; done
record container-removed bash "$r/control/remove-container.sh"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-removal-docker"
diff <(grep -v "$name" "$r/evidence/before-docker" | sort) "$r/evidence/after-removal-docker" && echo "running containers identical to the list before the scene"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical"
df -k . > "$r/evidence/host-after"

#!/bin/bash
# Strict digest check of the four staged successors (the two earlier attempts were malformed by the operator), then park.
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); b=$(cd "$r/.." && pwd); e="$r/evidence"
d=(docker --context orbstack); id=$(cat "$e/id"); g=("${d[@]}" exec -i "$id")
record() { "$r/control/record.sh" "$@"; }
name=yofc-component-purge-interrupt-r353-20261207
: > "$e/staged-r354.sha256"
while read -r pkg role; do
    printf '%s  /srv/yofc-r353/%s-r354.deb\n' "$(cat "$e/build-$pkg-sha256")" "$role" >> "$e/staged-r354.sha256"
done <<'LIST'
kura-management-ui gwt
kura-deployment deployment
kura-wires wires
kura-position position
LIST
"${d[@]}" start "$id" >/dev/null
for attempt in $(seq 1 60); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && break; sleep 1; done
"${d[@]}" cp "$e/staged-r354.sha256" "$id:/srv/yofc-r353/staged-r354.sha256"
record staged-digests-recheck-3 "${g[@]}" bash -ec 'cd /srv/yofc-r353 && sha256sum --strict --check staged-r354.sha256'
record park-3 bash "$b/component-purge-interrupt-r353/control/scene.sh" park
record protected-after-3 bash "$b/nm-handback-publication-r229/control/protected.sh"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | grep -v "$name" | sort > "$e/after-docker"
orbctl list --running > "$e/after-orb"; prlctl list -o uuid --no-header > "$e/after-parallels"
for n in docker orb parallels; do diff "$e/before-$n" "$e/after-$n" > "$e/diff-$n.txt"; echo "diff-$n lines=$(wc -l < "$e/diff-$n.txt" | tr -d ' ')"; done
df -k . > "$e/host-after"

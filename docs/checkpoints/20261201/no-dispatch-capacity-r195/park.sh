#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
id=$(cat "$e/id")
d=(docker --context orbstack)
test "$(jq -r .pass "$e/browser-cold.json")" = true
test "$(jq -r .active "$e/cold-native.json")" = 64
test "$( "${d[@]}" inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{.HostConfig.NetworkMode}} {{json .Mounts}}' "$id")" = 'r195-no-dispatch-capacity none []'
test "$( "${d[@]}" exec "$id" stat -c '%d:%i' /)" = "$(jq -r .root "$e/cold-native.json")"
while IFS=$'\t' read -r name sha pinned path; do
    file="$(dirname "$r")/$path"
    test "$(shasum -a 256 "$file" | awk '{print $1}')" = "$sha"
    printf '%s  packages/%s.deb\n' "$sha" "$sha"
done < "$r/control/input-pins.tsv" > "$e/duplicate-staging.sha"
"${d[@]}" exec "$id" systemctl stop r195-packages.service
df -Pk . | awk 'NR==2{print "host_before_cleanup_KiB\t" $4}' >> "$e/space.tsv"
"${d[@]}" exec -i "$id" python3 -B -c "$(cat "$r/control/cleanup-guest.py")" < "$e/duplicate-staging.sha" > "$e/staging-cleanup.tsv"
df -Pk . | awk 'NR==2{print "host_after_cleanup_KiB\t" $4}' >> "$e/space.tsv"
printf 'cleanup-verified-package-staging\t0\n' >> "$e/exit-codes.tsv"
bash "$r/control/scene.sh" park > "$e/park.log"
"${d[@]}" inspect -f '{{.Id}} {{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}} {{index .Config.Labels "org.yofc.kura.fixture"}}' "$id" >> "$e/park.log"
test "$( "${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}}' "$id")" = 'exited 0 false'
printf 'park-owned-root\t0\n' >> "$e/exit-codes.tsv"
"${d[@]}" inspect -f '{{.Id}} {{.State.Status}} {{.State.StartedAt}} {{.State.Pid}}' yofc-handoff-capacity-r190b-20261203 > "$e/r190-after.txt"
cmp "$e/r190-before.txt" "$e/r190-after.txt"
test "$( "${d[@]}" exec 55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead stat -c '%d:%i' /)" = '246:12555351'
printf 'root=246:12555351\n' >> "$e/r190-after.txt"
orbctl run -m 01M8RG4NQQ4MX3X2VCGE9BRFWF -u root -w / sh -ec 'stat -c %d:%i /; cat /proc/sys/kernel/random/boot_id' > "$e/r21-after.txt"
cmp "$e/r21-before.txt" "$e/r21-after.txt"
printf 'protected-scene-identities\t0\n' >> "$e/exit-codes.tsv"
df -Pk . | awk 'NR==2{print "host_after_round_KiB\t" $4}' >> "$e/space.tsv"
awk '$1=="host_before_cleanup_KiB"{before=$2}$1=="host_after_cleanup_KiB"{after=$2}
    $1=="host_baseline_KiB"{baseline=$2}$1=="host_after_round_KiB"{final=$2}
    END{print "host_available_during_cleanup_KiB\t" after-before;print "host_available_round_delta_KiB\t" final-baseline}' "$e/space.tsv" >> "$e/space.tsv"

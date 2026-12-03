#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
id=$(cat "$e/id")
d=(docker --context orbstack)
test "$(jq -r .pass "$e/browser-cold.json")" = true
test "$(jq -r .probe.state "$e/cold-native.json")" = NOT_ADMITTED
test "$(jq -r .old.state "$e/original-authority-cold.json")" = UNRESOLVED
test "$( "${d[@]}" inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{.HostConfig.NetworkMode}} {{json .Mounts}}' "$id")" = 'r199-dual-history-capacity none []'
test "$( "${d[@]}" exec "$id" stat -c '%d:%i' /)" = "$(jq -r .root "$e/cold-native.json")"
while IFS=$'\t' read -r role sha revision relative; do
    test "$(shasum -a 256 "$(dirname "$r")/$relative" | awk '{print $1}')" = "$sha"
    printf '%s  packages/%s.deb\n' "$sha" "$sha"
done < "$r/control/input-pins.tsv" > "$e/duplicate-staging.sha"
unit=$(sed -En 's/^systemd-run --unit=([^ ]+) .*/\1.service/p' "$r/control/install.sh")
[[ "$unit" =~ ^r199-packages\.service$ ]]
"${d[@]}" exec "$id" systemctl stop "$unit"
df -Pk . | awk 'NR==2{print "host_before_guest_cleanup_KiB\t" $4}' >> "$e/space.tsv"
"${d[@]}" exec -i "$id" python3 -B -c "$(cat "$r/control/cleanup-guest.py")" < "$e/duplicate-staging.sha" > "$e/guest-staging-cleanup.tsv"
df -Pk . | awk 'NR==2{print "host_after_guest_cleanup_KiB\t" $4}' >> "$e/space.tsv"
printf 'cleanup-verified-guest-staging\t0\n' >> "$e/exit-codes.tsv"
bash "$r/control/scene.sh" park > "$e/park.log"
"${d[@]}" inspect -f '{{.Id}} {{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}} {{index .Config.Labels "org.yofc.kura.fixture"}}' "$id" >> "$e/park.log"
test "$( "${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}}' "$id")" = 'exited 0 false'
printf 'park-dual-history-capacity-root\t0\n' >> "$e/exit-codes.tsv"
"${d[@]}" inspect -f '{{.Id}} {{.State.Status}} {{.State.StartedAt}} {{.State.Pid}}' yofc-handoff-capacity-r190b-20261203 yofc-no-dispatch-capacity-r195-20261203 yofc-no-dispatch-terminal-r196-20261203 yofc-generation-history-r197-20261203 yofc-generation-preflight-r197b-20261203 yofc-generation-history-r198-20261203 > "$e/preserved-after.txt"
cmp "$e/preserved-before.txt" "$e/preserved-after.txt"
test "$( "${d[@]}" exec 55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead stat -c '%d:%i' /)" = '246:12555351'
printf 'r190_root=246:12555351\n' >> "$e/preserved-after.txt"
orbctl run -m 01M8RG4NQQ4MX3X2VCGE9BRFWF -u root -w / sh -ec 'stat -c %d:%i /; cat /proc/sys/kernel/random/boot_id' > "$e/r21-after.txt"
cmp "$e/r21-before.txt" "$e/r21-after.txt"
printf 'protected-scene-identities\t0\n' >> "$e/exit-codes.tsv"
df -Pk . | awk 'NR==2{print "host_end_KiB\t" $4}' >> "$e/space.tsv"

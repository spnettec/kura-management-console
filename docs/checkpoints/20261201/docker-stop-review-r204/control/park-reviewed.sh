#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
d=(docker --context orbstack)
id=$(cat "$e/id")
test "$("${d[@]}" inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'r204-docker-stop-review []'
test "$("${d[@]}" exec "$id" docker info --format '{{.ID}} {{.DockerRootDir}} {{.Architecture}} {{.ServerVersion}} {{.Driver}}')" = "$(cat "$e/dedicated-engine.txt")"
op=$(jq -er .maintenanceOperationId "$e/ui-freeze.json")
old=$(jq -er .oldGeneration.containerId "$e/completed-original.json")
new=$(jq -er .newGeneration.containerId "$e/completed-original.json")
"${d[@]}" exec "$id" cat "/var/lib/yofc-console-installations/operations/$op.json" > "$e/completed-before-park.json"
cmp "$e/completed-original.json" "$e/completed-before-park.json"
test "$("${d[@]}" exec "$id" docker inspect -f '{{.State.Status}} {{.State.ExitCode}} {{.State.Pid}}' "$old")" = 'exited 0 0'
test "$("${d[@]}" exec "$id" docker inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{range .Mounts}}{{.Name}}{{end}}' r204-db)" = 'r204-db r204-pg-data'
"${d[@]}" exec "$id" docker stop -s SIGINT -t 30 "$new" >/dev/null
"${d[@]}" exec "$id" docker stop -t 25 r204-db >/dev/null
"${d[@]}" exec "$id" docker inspect -f '{{.Id}} {{.State.Status}} {{.State.ExitCode}} {{.State.Pid}} {{.State.OOMKilled}}' "$old" "$new" r204-db > "$e/nested-parked.tsv"
test "$(awk '$2=="exited" && $3==0 && $4==0 && $5=="false"{n++} END{print n+0}' "$e/nested-parked.tsv")" = 3
test -z "$("${d[@]}" exec "$id" docker ps -q)"
"${d[@]}" exec "$id" systemctl stop yofc-r204-docker.service
"${d[@]}" exec "$id" stat -c 'Root %d:%i' / > "$e/root-before-poweroff.txt"
grep -Fx "$(cat "$e/root-before-poweroff.txt")" "$e/scene.log" > /dev/null
"${d[@]}" exec "$id" systemctl poweroff --no-block
for attempt in {1..45}; do
    test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break
    sleep 1
done
"${d[@]}" inspect -f '{{.Id}} {{.State.Status}} {{.State.ExitCode}} {{.State.Pid}} {{.State.OOMKilled}}' "$id" > "$e/outer-parked.tsv"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.Pid}} {{.State.OOMKilled}}' "$id")" = 'exited 0 false'
"${d[@]}" logs "$id" > "$r/private/outer-systemd.log" 2>&1
sed -E 's/\x1B\[[0-9;]*[mK]//g' "$r/private/outer-systemd.log" | tail -30 > "$e/systemd-poweroff.txt"
"${d[@]}" cp "$id:/var/lib/yofc-console-installations/operations/$op.json" - | tar -xOf - > "$e/completed-after-park.json"
cmp "$e/completed-original.json" "$e/completed-after-park.json"
"${d[@]}" inspect -f '{{.Id}} {{.State.Status}} {{.State.StartedAt}} {{.State.Pid}}' 55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead > "$e/protected-after.txt"
"${d[@]}" exec 55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead stat -c 'root=%d:%i' / >> "$e/protected-after.txt"
orbctl run -m 01M8RG4NQQ4MX3X2VCGE9BRFWF sh -c 'stat -c "root=%d:%i" /; cat /proc/sys/kernel/random/boot_id' >> "$e/protected-after.txt"
"${d[@]}" inspect -f '{{.Id}} {{.State.Status}} {{.State.ExitCode}} {{.State.Pid}}' aba545eb909bde5223555da4925e7ff524491a569fa5e2566b0c199fd6b1a4fb >> "$e/protected-after.txt"
cmp "$e/protected-before.txt" "$e/protected-after.txt"
"${d[@]}" cp "aba545eb909bde5223555da4925e7ff524491a569fa5e2566b0c199fd6b1a4fb:/var/lib/yofc-console-installations/operations/3a8b2c61-fa1e-4154-9b91-0cc0d251b5e8.json" - | tar -xOf - > "$e/r203-original-after.json"
cmp "$e/r203-untouched-original.json" "$e/r203-original-after.json"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' > "$e/after-docker"
orbctl list --running > "$e/after-orb"
prlctl list -o uuid --no-header > "$e/after-parallels"
for item in docker orb parallels; do cmp <(sort "$e/before-$item") <(sort "$e/after-$item"); done
df -Pk . | awk 'NR==2{print "host_after_KiB\t" $4}' >> "$e/space.tsv"
du -sk "$r" | awk '{print "retained_workspace_KiB\t" $1}' >> "$e/space.tsv"
awk '/^host_baseline/{baseline=$2} /^host_after/{print "host_delta_KiB\t" $2-baseline}' "$e/space.tsv" > "$e/space.delta"
cat "$e/space.delta" >> "$e/space.tsv"
printf 'workspace_directory_reduction_KiB\t0\n' >> "$e/space.tsv"
printf 'same-original-completion-cold-read-and-normal-poweroff\t0\n' >> "$e/exit-codes.tsv"

#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
d=(docker --context orbstack)
id=$(cat "$e/id")
op=$(jq -er .maintenanceOperationId "$e/ui-freeze.json")
deployment=$(jq -er .deploymentId "$e/ui-deploy.json")
test "$("${d[@]}" inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'r203-docker-stop []'
test "$("${d[@]}" exec "$id" docker info --format '{{.ID}} {{.DockerRootDir}} {{.Architecture}} {{.ServerVersion}} {{.Driver}}')" = "$(cat "$e/dedicated-engine.txt")"
"${d[@]}" exec "$id" cat "/var/lib/yofc-console-installations/operations/$op.json" > "$e/unknown-before-park.json"
cmp "$e/unknown-after-fresh-browser.json" "$e/unknown-before-park.json"
test "$("${d[@]}" exec "$id" docker inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{range .Mounts}}{{.Name}}{{end}}' r203-db)" = 'r203-db r203-pg-data'
center=$(jq -er .oldGeneration.containerId "$e/unknown-before-park.json")
test "$("${d[@]}" exec "$id" docker inspect -f '{{.State.Status}} {{.State.ExitCode}} {{.State.Pid}} {{.HostConfig.RestartPolicy.Name}}' "$center")" = 'exited 0 0 no'
"${d[@]}" exec "$id" docker stop -t 25 r203-db >/dev/null
"${d[@]}" exec "$id" docker inspect -f '{{.Id}} {{.State.Status}} {{.State.ExitCode}} {{.State.Pid}} {{.State.OOMKilled}}' "$center" r203-db > "$e/nested-parked.tsv"
test "$(awk '$2=="exited" && $3==0 && $4==0 && $5=="false"{n++} END{print n+0}' "$e/nested-parked.tsv")" = 2
test -z "$("${d[@]}" exec "$id" docker ps -q)"
"${d[@]}" exec "$id" systemctl stop yofc-r203-docker.service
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
"${d[@]}" inspect -f '{{.Id}} {{.State.Status}} {{.State.StartedAt}} {{.State.Pid}}' 55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead > "$e/protected-after.txt"
"${d[@]}" exec 55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead stat -c 'root=%d:%i' / >> "$e/protected-after.txt"
orbctl run -m 01M8RG4NQQ4MX3X2VCGE9BRFWF sh -c 'stat -c "root=%d:%i" /; cat /proc/sys/kernel/random/boot_id' >> "$e/protected-after.txt"
cmp "$e/protected-before.txt" "$e/protected-after.txt"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' > "$e/after-docker"
orbctl list --running > "$e/after-orb"
prlctl list -o uuid --no-header > "$e/after-parallels"
for item in docker orb parallels; do
    cmp <(sort "$e/before-$item") <(sort "$e/after-$item")
done
df -Pk . | awk 'NR==2{print "host_after_KiB\t" $4}' >> "$e/space.tsv"
du -sk "$r" | awk '{print "retained_workspace_KiB\t" $1}' >> "$e/space.tsv"
awk '/^host_baseline/{baseline=$2} /^host_after/{print "host_delta_KiB\t" $2-baseline}' "$e/space.tsv" > "$e/space.delta"
cat "$e/space.delta" >> "$e/space.tsv"
printf 'workspace_directory_reduction_KiB\t0\n' >> "$e/space.tsv"
printf 'retained-unknown-frozen-fence-and-scene-normal-poweroff\t0\n' >> "$e/exit-codes.tsv"

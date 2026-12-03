#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
id=$(cat "$r/evidence/id")
d=(docker --context orbstack)
test "$("${d[@]}" inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'r206-container-factory []'
archive="$r/../docker-console-host-r188/artifacts/docker-engine-bins.tar"
test "$(shasum -a 256 "$archive" | cut -d ' ' -f1)" = eb18a5992a5e07f176d672366f74c961e633091bd838a438f986455d411b6ae4
"${d[@]}" exec "$id" test ! -e /usr/bin/dockerd
"${d[@]}" cp -L "$archive" "$id:/srv/yofc-r206/docker-engine-bins.tar"
"${d[@]}" cp "$r/control/yofc-r206-docker.service" "$id:/etc/systemd/system/yofc-r206-docker.service"
"${d[@]}" cp "$r/control/workload.sh" "$id:/srv/yofc-r206/workload.sh"
"${d[@]}" exec -i "$id" bash -s <<'GUEST'
set -euo pipefail
cd /srv/yofc-r206
test "$(stat -c '%d:%i' /)" = 1048610:12956569
test "$(tar -tf docker-engine-bins.tar | sort | xargs)" = 'containerd containerd-shim-runc-v2 docker docker-init docker-proxy dockerd runc'
tar --no-same-owner -xf docker-engine-bins.tar -C /usr/bin
chown root:root /usr/bin/{docker,dockerd,containerd,containerd-shim-runc-v2,runc,docker-proxy,docker-init}
systemctl daemon-reload
systemctl start yofc-r206-docker.service
for attempt in {1..30}; do docker info >/dev/null 2>&1 && break; sleep 1; done
test "$(docker info --format '{{.DockerRootDir}}')" = /var/lib/yofc-r206-docker
test -z "$(docker ps -aq)"
test -z "$(docker volume ls -q)"
chmod 0755 workload.sh
GUEST
base=sha256:abbc135a7d3909a5eb6a56aac4c769cf15be025e3c9e226b8660f2b2b378158b
"${d[@]}" save "$base" | "${d[@]}" exec -i "$id" docker load
"${d[@]}" exec -i "$id" bash -s -- "$base" <<'GUEST'
set -euo pipefail
source=$1
test "$(docker image inspect "$source" --format '{{.Architecture}}')" = arm64
stage=$(docker create --name r206-image-staging --label org.yofc.kura.fixture=r206-image-staging "$source")
test "$(docker inspect -f '{{.State.Status}} {{.HostConfig.Privileged}} {{json .Mounts}}' "$stage")" = 'created false []'
docker cp /srv/yofc-r206/workload.sh "$stage:/usr/local/bin/r206-workload.sh"
docker commit --change 'ENTRYPOINT ["/usr/local/bin/r206-workload.sh"]' --change 'CMD []' --change 'LABEL org.yofc.kura.fixture=r206-workload-image' "$stage" yofc-r206-workload:1
docker rm "$stage"
docker volume create --label org.yofc.kura.fixture=r206-business r206-business
docker image inspect yofc-r206-workload:1 --format '{{.Id}} {{.Architecture}} {{json .Config.Entrypoint}}'
docker volume inspect r206-business
docker version
stat -c 'engine socket %a %U:%G' /run/docker.sock
systemctl show -p MainPID -p InvocationID -p ActiveState kura
GUEST

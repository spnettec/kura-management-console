#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
id=$(cat "$r/evidence/id")
d=(docker --context orbstack)
test "$("${d[@]}" inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'r207-container-startup []'
archive="$r/../docker-console-host-r188/artifacts/docker-engine-bins.tar"
test "$(shasum -a 256 "$archive" | cut -d ' ' -f1)" = eb18a5992a5e07f176d672366f74c961e633091bd838a438f986455d411b6ae4
"${d[@]}" exec "$id" test ! -e /usr/bin/dockerd
"${d[@]}" cp -L "$archive" "$id:/srv/yofc-r207/docker-engine-bins.tar"
"${d[@]}" cp "$r/control/yofc-r207-docker.service" "$id:/etc/systemd/system/yofc-r207-docker.service"
"${d[@]}" cp "$r/control/workload.sh" "$id:/srv/yofc-r207/workload.sh"
"${d[@]}" cp "$r/control/http-handler.sh" "$id:/srv/yofc-r207/http-handler.sh"
"${d[@]}" exec -i "$id" bash -s <<'GUEST'
set -euo pipefail
cd /srv/yofc-r207
test "$(stat -c '%d:%i' /)" = 1048696:12970533
test "$(tar -tf docker-engine-bins.tar | sort | xargs)" = 'containerd containerd-shim-runc-v2 docker docker-init docker-proxy dockerd runc'
tar --no-same-owner -xf docker-engine-bins.tar -C /usr/bin
chown root:root /usr/bin/{docker,dockerd,containerd,containerd-shim-runc-v2,runc,docker-proxy,docker-init}
systemctl daemon-reload
systemctl start yofc-r207-docker.service
for attempt in {1..30}; do docker info >/dev/null 2>&1 && break; sleep 1; done
test "$(docker info --format '{{.DockerRootDir}}')" = /var/lib/yofc-r207-docker
test -z "$(docker ps -aq)"
test -z "$(docker volume ls -q)"
chmod 0755 workload.sh http-handler.sh
GUEST
base=sha256:abbc135a7d3909a5eb6a56aac4c769cf15be025e3c9e226b8660f2b2b378158b
"${d[@]}" save "$base" | "${d[@]}" exec -i "$id" docker load
"${d[@]}" exec -i "$id" bash -s -- "$base" <<'GUEST'
set -euo pipefail
source=$1
test "$(docker image inspect "$source" --format '{{.Architecture}}')" = arm64
stage=$(docker create --name r207-image-staging --label org.yofc.kura.fixture=r207-image-staging "$source")
test "$(docker inspect -f '{{.State.Status}} {{.HostConfig.Privileged}} {{json .Mounts}}' "$stage")" = 'created false []'
docker cp /srv/yofc-r207/workload.sh "$stage:/usr/local/bin/r207-workload.sh"
docker cp /srv/yofc-r207/http-handler.sh "$stage:/usr/local/bin/r207-http-handler.sh"
docker commit --change 'ENTRYPOINT ["/usr/local/bin/r207-workload.sh"]' --change 'CMD []' --change 'LABEL org.yofc.kura.fixture=r207-workload-image' "$stage" yofc-r207-workload:2
docker rm "$stage"
docker volume create --label org.yofc.kura.fixture=r207-business r207-business
docker image inspect yofc-r207-workload:2 --format '{{.Id}} {{.Architecture}} {{json .Config.Entrypoint}}'
docker volume inspect r207-business
docker version
stat -c 'engine socket %a %U:%G' /run/docker.sock
systemctl show -p MainPID -p InvocationID -p ActiveState kura
GUEST

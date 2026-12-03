#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
id=$(cat "$e/id")
d=(docker --context orbstack)
test "$("${d[@]}" inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'r203-docker-stop []'
"${d[@]}" exec "$id" test ! -e /usr/bin/dockerd
shasum -a 256 "$r/artifacts/docker-engine-bins.tar" > "$e/engine-archive.sha256"
"${d[@]}" cp -L "$r/artifacts/docker-engine-bins.tar" "$id:/srv/yofc-r203/docker-engine-bins.tar"
"${d[@]}" cp "$r/control/yofc-r203-docker.service" "$id:/etc/systemd/system/yofc-r203-docker.service"
"${d[@]}" cp "$r/control/cockpit-relay.py" "$id:/srv/yofc-r203/cockpit-relay.py"
"${d[@]}" cp "$r/control/setup-console.py" "$id:/srv/yofc-r203/setup-console.py"
"${d[@]}" cp "$r/private/pki" "$id:/srv/yofc-r203/pki"
"${d[@]}" cp "$r/private/console" "$id:/srv/yofc-r203/console"
"${d[@]}" cp "$r/private/pg.env" "$id:/srv/yofc-r203/pg.env"
"${d[@]}" exec "$id" bash -ec '
set -euo pipefail
cd /srv/yofc-r203
expected="containerd containerd-shim-runc-v2 docker docker-init docker-proxy dockerd runc"
test "$(tar -tf docker-engine-bins.tar | sort | xargs)" = "$expected"
tar --no-same-owner -xf docker-engine-bins.tar -C /usr/bin
chown root:root /usr/bin/{docker,dockerd,containerd,containerd-shim-runc-v2,runc,docker-proxy,docker-init}
systemctl daemon-reload
systemctl start yofc-r203-docker.service
for n in {1..30}; do docker info >/dev/null 2>&1 && break; sleep 1; done
test "$(docker info --format "{{.DockerRootDir}}")" = /var/lib/yofc-r203-docker
printf "127.0.0.1 r203-center.test\n" >> /etc/hosts
'
"${d[@]}" exec "$id" docker info --format '{{.ID}} {{.DockerRootDir}} {{.Architecture}} {{.ServerVersion}} {{.Driver}}' > "$e/dedicated-engine.txt"
pgimage=sha256:c54a696c68013b2f8f42f479e00a2b6ad24c5ef10ee31cdfb8972cec3dad7eb7
"${d[@]}" save "$pgimage" | "${d[@]}" exec -i "$id" docker load > "$e/pg-image-load.txt"
"${d[@]}" exec "$id" bash -ec '
set -euo pipefail
! docker container inspect r203-db >/dev/null 2>&1
! docker volume inspect r203-pg-data >/dev/null 2>&1
docker volume create --label org.yofc.kura.fixture=r203-db r203-pg-data
docker run -d --name r203-db --label org.yofc.kura.fixture=r203-db --restart=no --memory=384m --env-file /srv/yofc-r203/pg.env --mount type=volume,src=r203-pg-data,dst=/var/lib/postgresql/data "$1"
for n in {1..30}; do docker exec r203-db pg_isready -U console -d console >/dev/null && break; sleep 1; done
docker exec r203-db pg_isready -U console -d console
' -- "$pgimage" > "$e/db-start.txt"
printf 'dedicated-engine-and-isolated-postgres\t0\n' >> "$e/exit-codes.tsv"

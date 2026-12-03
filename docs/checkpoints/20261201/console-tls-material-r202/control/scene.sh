#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
p="$r/private"
u=org.yofc.kura.fixture
label=r202-tls-material
image=sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e
pg_image=sha256:c54a696c68013b2f8f42f479e00a2b6ad24c5ef10ee31cdfb8972cec3dad7eb7
base=fd1f9063b59f96f3baedf08ea8475eaa8f3db881
network=yofc-r202-tls-material-net
center_volume=yofc-r202-tls-material-state
pg_volume=yofc-r202-tls-material-db
center=yofc-r202-tls-material-center
pg=yofc-r202-tls-material-pg
state=/var/lib/kura-management-console
dc(){ docker --context orbstack "$@"; }
test "$(dc image inspect -f '{{.Os}}/{{.Architecture}} {{index .Config.Labels "org.opencontainers.image.revision"}}' "$image")" = "linux/arm64 $base"
test "$(dc image inspect -f '{{.Architecture}}' "$pg_image")" = arm64
repo=$(dirname "$(dirname "$r")")/kura-management-console
sources=(Cargo.toml Cargo.lock rust-toolchain.toml crates migrations docker frontend/react docs/openapi-v1.json)
git -C "$repo" diff --exit-code "$base" HEAD -- "${sources[@]}"
git -C "$repo" diff --exit-code HEAD -- "${sources[@]}"
printf 'image\t%s\nsource\t%s\nHEAD\t%s\n' "$image" "$base" "$(git -C "$repo" rev-parse HEAD)" > "$e/image-lineage.tsv"
for exact in "$center" "$pg"; do ! dc container inspect "$exact" >/dev/null 2>&1 || exit 45; done
for exact in "$center_volume" "$pg_volume"; do ! dc volume inspect "$exact" >/dev/null 2>&1 || exit 46; done
! dc network inspect "$network" >/dev/null 2>&1 || exit 47
dc ps -q | sort > "$e/before-docker-running.txt"
orbctl list -f json | jq -r '.[]|select(.state=="running")|[.id,.name]|@tsv' > "$e/before-orb-running.tsv"
prlctl list -o uuid --no-header > "$e/before-parallels-running.txt"
df -Pk . | awk 'NR==2{print "host_baseline_KiB\t" $4}' > "$e/space.tsv"
{
    printf 'POSTGRES_USER=r202_console\nPOSTGRES_DB=r202_console\nPOSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 24)"
} > "$p/pg.env"
printf 'R202-Aa9-%s\n' "$(openssl rand -hex 22)" > "$p/admin-password"
dc network create --internal --subnet 10.246.202.0/28 --label "$u=$label" "$network" > "$e/network-id"
dc volume create --label "$u=$label" "$center_volume" > "$e/center-volume"
dc volume create --label "$u=$label" "$pg_volume" > "$e/pg-volume"
dc run -d --name "$pg" --label "$u=$label" --network "$network" --memory 384m --restart no \
    --env-file "$p/pg.env" --mount "type=volume,source=$pg_volume,target=/var/lib/postgresql/data" "$pg_image" > "$e/pg-id"
dc run -d --name "$center" --label "$u=$label" --network "$network" --memory 512m --restart no \
    --mount "type=volume,source=$center_volume,target=$state" "$image" > "$e/center-id"
cid=$(cat "$e/center-id")
pid=$(cat "$e/pg-id")
for attempt in {1..45}; do
    if dc exec "$cid" curl -ksSf https://127.0.0.1:18443/health/live >/dev/null; then break; fi
    sleep 1
done
dc exec "$cid" curl -ksSf https://127.0.0.1:18443/health/live >/dev/null
for attempt in {1..45}; do
    if dc exec "$pid" pg_isready -U r202_console -d r202_console >/dev/null; then break; fi
    sleep 1
done
dc exec "$pid" pg_isready -U r202_console -d r202_console >/dev/null
dc inspect -f '{{.Id}} {{.Name}} {{.Image}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{range .Mounts}}{{.Type}}:{{.Name}}={{.Destination}} {{end}}' "$cid" "$pid" > "$e/scene.tsv"
dc network inspect -f '{{.Id}} {{.Internal}} {{index .Labels "org.yofc.kura.fixture"}}' "$network" >> "$e/scene.tsv"
dc exec -u console "$cid" stat -c 'root=%d:%i mode=%a uid=%u' "$state" > "$e/root-baseline.txt"
dc exec -u console "$cid" /usr/local/bin/yofc-management-console installation-credential > "$p/credential.json"
dc exec "$cid" sh -ec 'cat /var/lib/kura-management-console/setup/bootstrap.pem' > "$e/bootstrap-public.pem"
dc exec "$cid" sh -ec 'stat -c "binary-owner=%u" /usr/local/bin/yofc-management-console; awk "/^Uid:/{print}" /proc/1/status; sha256sum /usr/local/bin/yofc-management-console; cd /usr/share/kura-management-console/react; sha256sum index.html assets/*' > "$e/runtime.txt"
printf 'scene-and-current-payload\t0\n' >> "$e/exit-codes.tsv"

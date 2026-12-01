#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
c=kura-management-console
tag=yofc-tls-r71
label=com.yofc.acceptance.run=r71-tls
http=22571
grpc=22572
test "$(docker context show)" = orbstack
for n in center pg; do
 ! docker inspect "$tag-$n" >/dev/null 2>&1 || exit 12
 ! docker volume inspect "$tag-$n-data" >/dev/null 2>&1 || exit 13
done
! docker network inspect "$tag" >/dev/null 2>&1 || exit 14
for p in "$http" "$grpc"; do ! lsof -nP -iTCP:"$p" -sTCP:LISTEN || exit 15; done
git -C "$c" diff --exit-code 80897d59 HEAD -- crates frontend/react docker migrations Cargo.toml Cargo.lock > "$r/evidence/runtime-diff.txt"
sed 's/@@SAN@@/DNS:localhost,IP:127.0.0.1/' "$c/docs/e2e-scripts-20261126/pki/pki-gen.sh" > "$r/control/gen.sh"
(cd "$r/private/pki" && bash "$r/control/gen.sh")
openssl rand -hex 32 > "$r/private/console/admin-password"
export POSTGRES_PASSWORD=$(openssl rand -hex 32)
printf '%s\n' "$POSTGRES_PASSWORD" > "$r/private/console/pg-password"
docker network create --label "$label" "$tag"
for n in center pg; do docker volume create --label "$label" "$tag-$n-data"; done
pg=sha256:c54a696c68013b2f8f42f479e00a2b6ad24c5ef10ee31cdfb8972cec3dad7eb7
image=sha256:55b40d1396e6e43b1a4ff1fdf541b23ad74c088bf963f001632f3922ea2bdd50
docker run -d --name "$tag-pg" --network "$tag" --label "$label" -v "$tag-pg-data:/var/lib/postgresql/data" -e POSTGRES_USER=console -e POSTGRES_PASSWORD -e POSTGRES_DB=console "$pg"
docker run -d --name "$tag-center" --network "$tag" --label "$label" -v "$tag-center-data:/var/lib/kura-management-console" -p 127.0.0.1:"$http":18443 -p 127.0.0.1:"$grpc":18444 "$image"
for i in $(seq 1 60); do
 if docker exec "$tag-pg" pg_isready -U console -d console >/dev/null && test "$(docker inspect -f '{{.State.Health.Status}}' "$tag-center")" = healthy; then break; fi; sleep 1
done
docker inspect -f '{{.Id}} {{.Image}} {{range .Mounts}}{{.Name}}={{.Destination}}{{end}} {{.State.StartedAt}}' "$tag-center" "$tag-pg" > "$r/evidence/identity.txt"
docker exec -u 0 "$tag-center" cat /var/lib/kura-management-console/setup/installation-credential.json > "$r/private/console/credential.json"
CONSOLE_ORIGIN="https://localhost:$http" ADMIN_USER=r71-admin ADMIN_PASSWORD="$(cat "$r/private/console/admin-password")" python3 -B "$c/docs/e2e-scripts-20261126/e2e-console-setup.py" --root "$r/private" --db-url "postgres://console:${POSTGRES_PASSWORD}@$tag-pg:5432/console"
curl --cacert "$r/private/pki/server-ca.pem" -fsS "https://localhost:$http/health/live"

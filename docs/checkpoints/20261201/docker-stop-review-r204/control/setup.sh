#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
id=$(cat "$e/id")
test "$(jq -r .pass "$e/ui-credential.json")" = true
test "$(docker inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'r204-docker-stop-review []'
test "$(docker exec "$id" docker info --format '{{.DockerRootDir}}')" = /var/lib/yofc-r204-docker
installid=$(jq -r .installationId "$e/ui-credential.json")
fp=$(jq -r .fingerprint "$e/ui-credential.json")
docker exec -i "$id" sh -ec 'umask 077; set -C; cat > /srv/yofc-r204/console/credential.json' < "$r/private/credential.json"
rc=0
docker exec -i "$id" bash -s -- "$installid" "$fp" > "$e/console-setup.log" 2>&1 <<'GUEST' || rc=$?
set -Eeuo pipefail
umask 077
cd /srv/yofc-r204
name=r204-center.test
actual=$(openssl s_client -connect 127.0.0.1:19443 -servername "$name" </dev/null 2>/dev/null | openssl x509 -outform DER | sha256sum | cut -d ' ' -f1)
test "$2" = "$actual"
python3 -c 'import json,sys; assert json.load(open("console/credential.json"))["installationId"]==sys.argv[1]' "$1"
printf 'bootstrap fingerprint verified %s %s\n' "$1" "$2"
export CONSOLE_ORIGIN="https://$name:19443" SETUP_GRPC_ADDRESS="0.0.0.0:18444"
export ADMIN_USER=r204-console-admin ADMIN_PASSWORD=$(cat console/admin-password)
db_ip=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' r204-db)
test "$(docker inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{range .Mounts}}{{.Name}}{{end}}' r204-db)" = 'r204-db r204-pg-data'
db_password=$(sed -n 's/^POSTGRES_PASSWORD=//p' pg.env)
python3 -B setup-console.py --root /srv/yofc-r204 --db-url "postgres://console:$db_password@$db_ip:5432/console"
for n in {1..30}; do
    if curl -fsS --cacert pki/server-ca.pem "$CONSOLE_ORIGIN/health/ready" 2>/dev/null; then
        printf '\n'
        exit 0
    fi
    sleep 1
done
exit 1
GUEST
printf 'pair-operations\t%s\n' "$rc" >> "$e/exit-codes.tsv"
if ((rc)); then printf 'Setup exit %d, original log retained\n' "$rc"; exit "$rc"; fi
cat "$e/console-setup.log"

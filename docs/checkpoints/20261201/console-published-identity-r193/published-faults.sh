#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
p="$r/private"
cid=$(cat "$e/center-id")
pid=$(cat "$e/pg-id")
volume=$(cat "$e/center-volume")
image=sha256:76758d6f3aee03519695fe02760ddeef46ff727f5e82c44ee5118d78d2c51af9
root=/var/lib/kura-management-console
origin=$(cat "$e/origin")
run=r193-published-identity
dc(){ docker --context orbstack "$@"; }
record(){ printf '%s\t%s\n' "$1" "$2" >> "$e/exit-codes.tsv"; }
guard(){
    test "$(dc inspect -f '{{.Id}} {{.Image}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{range .Mounts}}{{.Type}}:{{.Name}}={{.Destination}}{{end}}' "$cid")" = "$cid $image $run volume:$volume=$root"
    test "$(dc volume inspect -f '{{index .Labels "org.yofc.kura.fixture"}}' "$volume")" = "$run"
}
volume_exec(){
    local readonly=$1
    shift
    local -a mode=(--mount "type=volume,source=$volume,target=$root")
    if [[ "$readonly" == ro ]]; then mode=(--mount "type=volume,source=$volume,target=$root,readonly"); fi
    guard
    dc run --rm --network none --memory 128m --user console --label "org.yofc.kura.fixture=$run" "${mode[@]}" --entrypoint /bin/bash "$image" -ec "cd $root; $1"
}
file_stamps='set -o pipefail; for folder in setup server-csr-requests; do test -d "$folder"; find "$folder" -type f -print0; done | sort -z | while IFS= read -r -d "" name; do sha256sum "$name"; stat -c "inode=%i mode=%a owner=%u file=%n" "$name"; done'
stat_root='stat -c "root=%d:%i mode=%a uid=%u" .'
snapshot(){ volume_exec ro "$file_stamps" > "$e/$1.tsv"; }
pg_count(){ dc exec "$pid" psql -U r193_console -d r193_console -v ON_ERROR_STOP=1 -Atc "select count(*) from pg_catalog.pg_tables where schemaname='public'"; }
down(){ test "$(dc inspect -f '{{.State.Status}}' "$cid")" = exited; }
error_read(){
    local stage=$1 rc=0
    volume_exec ro '/usr/local/bin/yofc-management-console installation-credential' > "$e/$stage-installer.log" 2>&1 || rc=$?
    test "$rc" = 1
    record "$stage-credential-read-refused" "$rc"
}
refused_start(){
    local stage=$1 extra=${2:-}
    dc start "$cid" >/dev/null
    for attempt in {1..30}; do if down; then break; fi; sleep 1; done
    down
    result=$(dc inspect -f '{{.State.ExitCode}} {{.State.OOMKilled}}' "$cid")
    test "$result" = '1 false'
    since=$(dc inspect -f '{{.State.StartedAt}}' "$cid")
    dc logs --since "$since" "$cid" > "$e/$stage-server.log" 2>&1
    grep -F 'published bootstrap identity is incomplete or requires review' "$e/$stage-server.log"
    if [[ -n "$extra" ]]; then grep -F "$extra" "$e/$stage-server.log"; fi
    if curl -fsS --max-time 5 --cacert "$e/bootstrap-public.pem" "$origin/health/live" > /dev/null 2> "$e/$stage-https.log"; then exit 51; fi
    record "$stage-start-refused" 1
    test "$(pg_count)" = 0
}
guard
jq -e '.pass and [.actions[].kind]==["pair","csr","import"]' "$e/browser-prepare.json" >/dev/null
csr=$(jq -r .original.requestId "$e/browser-prepare.json")
[[ "$csr" =~ ^[0-9a-f-]{36}$ ]]
test "$(pg_count)" = 0
snapshot bootstrap-before
volume_exec ro "$stat_root" > "$e/volume-reader-root.txt"
cmp "$e/root-baseline.txt" "$e/volume-reader-root.txt"
dc stop -s SIGINT -t 30 "$cid" >/dev/null
down
test "$(dc inspect -f '{{.State.ExitCode}} {{.State.OOMKilled}}' "$cid")" = '1 false'
dc logs "$cid" 2>&1 | grep -F 'setup interrupted; preserve original records' > "$e/setup-stop.log"
record graceful-unconfigured-stop 0
volume_exec rw 'umask 077; test -f setup/bootstrap.pem && test ! -L setup/bootstrap.pem && test ! -e .r193-original; mkdir .r193-original; mv -T setup/bootstrap.pem .r193-original/original-bootstrap.pem; sync -f .'
snapshot missing-before-start
awk '!/setup\/bootstrap\.pem$/{print}' "$e/bootstrap-before.tsv" > "$e/bootstrap-without-cert.tsv"
cmp "$e/bootstrap-without-cert.tsv" "$e/missing-before-start.tsv"
error_read missing-published
refused_start missing-published
snapshot missing-after-start
cmp "$e/missing-before-start.tsv" "$e/missing-after-start.tsv"
volume_exec rw 'umask 077; test ! -e setup/bootstrap.pem && test ! -L setup/bootstrap.pem; openssl req -new -x509 -key setup/bootstrap.key -config setup/bootstrap-request.cnf -days 7 -set_serial 193 -subj "/CN=YOFC installation setup" -addext "basicConstraints=critical,CA:FALSE" -addext "extendedKeyUsage=serverAuth" -addext "subjectAltName=DNS:localhost,IP:127.0.0.1" -out setup/bootstrap.pem; sync -f .'
volume_exec ro 'for cert in .r193-original/original-bootstrap.pem setup/bootstrap.pem; do printf "%s\t" "$cert"; openssl x509 -in "$cert" -outform DER | sha256sum; printf "%s\t" "$cert"; openssl x509 -in "$cert" -pubkey -noout | openssl pkey -pubin -outform DER | sha256sum; done' > "$e/replacement-public-comparison.tsv"
python3 - "$e/replacement-public-comparison.tsv" <<'PY'
from pathlib import Path
import sys
rows=[line.split()[1] for line in Path(sys.argv[1]).read_text().splitlines()]
assert len(rows)==4 and rows[0]!=rows[2] and rows[1]==rows[3]
PY
snapshot substitute-before-start
error_read substitute-published
refused_start substitute-published 'bootstrap identity changed'
snapshot substitute-after-start
cmp "$e/substitute-before-start.tsv" "$e/substitute-after-start.tsv"
volume_exec rw 'umask 077; test -f setup/bootstrap.pem && test ! -L setup/bootstrap.pem && test -f .r193-original/original-bootstrap.pem && test ! -L .r193-original/original-bootstrap.pem && test ! -e .r193-original/rejected-bootstrap.pem; mv -T setup/bootstrap.pem .r193-original/rejected-bootstrap.pem; mv -T .r193-original/original-bootstrap.pem setup/bootstrap.pem; sync -f .'
snapshot bootstrap-restored
cmp "$e/bootstrap-before.tsv" "$e/bootstrap-restored.tsv"
volume_exec ro "$stat_root" > "$e/root-restored.txt"
cmp "$e/root-baseline.txt" "$e/root-restored.txt"
volume_exec ro '/usr/local/bin/yofc-management-console installation-credential' > "$p/credential-restored.json"
cmp "$p/credential.json" "$p/credential-restored.json"
record original-restoration 0
dc start "$cid" >/dev/null
for attempt in {1..45}; do if curl -fsS --max-time 4 --cacert "$e/bootstrap-public.pem" "$origin/health/live" >/dev/null 2>&1; then break; fi; sleep 1; done
curl -fsS --max-time 5 --cacert "$e/bootstrap-public.pem" "$origin/health/live" >/dev/null
test "$(pg_count)" = 0
printf 'public_tables_before_setup\t0\n' > "$e/db-before.tsv"
record same-root-cold-setup-listener 0

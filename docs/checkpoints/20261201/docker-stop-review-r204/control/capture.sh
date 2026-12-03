#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
id=$(cat "$e/id")
stage=$1
deployment=$(jq -r .deploymentId "$e/ui-deploy.json")
test "$(docker inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'r204-docker-stop-review []'
docker exec -i "$id" bash -s -- "$deployment" "$stage" > "$e/capture-$stage.txt" <<'GUEST'
set -euo pipefail
export PYTHONPATH=/usr/lib/kura-management-console
cd /srv/yofc-r204
test "$(docker info --format '{{.DockerRootDir}}')" = /var/lib/yofc-r204-docker
test "$(docker inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{range .Mounts}}{{.Name}}{{end}}' r204-db)" = 'r204-db r204-pg-data'
python3 -B - "$1" "$2" <<'PY'
from docker_control import DockerControl
from pathlib import Path
import json
import ssl
import subprocess
import sys
import urllib.request

deployment, stage=sys.argv[1:]
control=DockerControl()
generation=control.generation(deployment)
process=control.runtime_process(generation)
container=control.managed_container(generation)
print('generation',generation['operationId'],generation['containerId'],generation['image']['imageId'])
print('process',process)
assert process['exeSha256']==generation['image']['binarySha256']
assert stage=='before' or generation['operationId']!=deployment
assert stage!='before' or generation['operationId']==deployment
print('console-volume',generation['volume'])

operation=json.loads(Path('console/setup-operation.json').read_text())['operationId']
root='/var/lib/kura-management-console'
paths=['console-config-active.json','tls-runtime-active.json',
       *[f'installation-generations/{operation}/{name}' for name in ('client-ca.pem','server.pem','settings.json','task-data.key')],
       f'setup-operations/{operation}.receipt.json']
for path in paths:
    digest=control.docker('exec','--user','console',generation['containerId'],'sha256sum',f'{root}/{path}').split()[0]
    print('state',digest,path)

origin='https://r204-center.test:19443'
tls=ssl.create_default_context(cafile='pki/server-ca.pem')
tls.verify_flags &= ~ssl.VERIFY_X509_STRICT
with urllib.request.urlopen(origin+'/health/ready',context=tls,timeout=10) as opened:
    ready=json.load(opened)
    assert opened.status==200 and ready['status']=='ready'
    print('HTTPS READY',ready['protocolMajor'])
auth={'username':'r204-console-admin','password':Path('console/admin-password').read_text().strip()}
req=urllib.request.Request(origin+'/api/v1/auth/login',data=json.dumps(auth).encode(),headers={'Origin':origin,'Content-Type':'application/json'})
with urllib.request.urlopen(req,context=tls,timeout=10) as opened:
    assert opened.status==200 and opened.headers.get('Set-Cookie') and json.load(opened)['csrf']
    print('original administrator login HTTP',opened.status)
for row in subprocess.check_output(['docker','exec','r204-db','psql','-X','-v','ON_ERROR_STOP=1','-A','-t',
        '-U','console','-d','console','-c',
        "SELECT system_identifier FROM pg_control_system(); SELECT id,tenant_id,username,role,enabled FROM mgmt_users ORDER BY id; SELECT count(*) FROM pg_catalog.pg_tables WHERE schemaname='public'; SELECT count(*) FROM mgmt_task_crypto;"],text=True).splitlines():
    print('db',row)
PY
GUEST
if [[ "$stage" != before ]]; then
    cmp <(sed -n '3,$p' "$e/capture-before.txt") <(sed -n '3,$p' "$e/capture-$stage.txt")
fi
printf 'capture-%s\t0\n' "$stage" >> "$e/exit-codes.tsv"
cat "$e/capture-$stage.txt"

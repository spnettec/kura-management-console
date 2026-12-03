#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
id=$(cat "$e/id")
test "$(docker --context orbstack inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'r204-docker-stop-review []'
op=$(jq -er .maintenanceOperationId "$e/ui-freeze.json")
deployment=$(jq -er .deploymentId "$e/ui-deploy.json")
test "$(docker --context orbstack exec "$id" docker info --format '{{.ID}} {{.DockerRootDir}} {{.Architecture}} {{.ServerVersion}} {{.Driver}}')" = "$(cat "$e/dedicated-engine.txt")"
docker --context orbstack exec -i "$id" bash -s -- "$op" "$deployment" > "$e/stopped-state-and-db.txt" <<'GUEST'
set -euo pipefail
cd /srv/yofc-r204
export PYTHONPATH=/usr/lib/kura-management-console PYTHONDONTWRITEBYTECODE=1
python3 -B - "$1" "$2" <<'PY'
from docker_maintenance import MaintenanceControl
from pathlib import Path
import json
import subprocess
import sys
control = MaintenanceControl()
record = control.record(sys.argv[1])
generation = control.generation(sys.argv[2])
assert record['phase'] == 'UNKNOWN' and record.get('stopReceipt') is None
assert 'stop' in record['receipts'] and 'stop' in record['intents']
assert set(record['stageIntents']) == set(record['stageClaims']) == {'freeze','stop'}
assert 'newGeneration' not in record
assert generation['containerId'] == record['oldGeneration']['containerId']
container = control.managed_container(generation)
assert not container['State']['Running'] and container['State']['Pid'] == 0
assert container['State']['ExitCode'] == 0 and not container['State']['OOMKilled']
assert container['HostConfig']['RestartPolicy']['Name'] == 'no'
volume = control.inspect('volume', generation['volume'])
assert volume['Labels']['com.yofc.console.deployment'] == sys.argv[2]
print('retained-volume', generation['volume'])
operation = json.loads(Path('console/setup-operation.json').read_text())['operationId']
paths = ['console-config-active.json','tls-runtime-active.json',
    *[f'installation-generations/{operation}/{name}' for name in ('client-ca.pem','server.pem','settings.json','task-data.key')],
    f'setup-operations/{operation}.receipt.json']
program = 'set -eu; cd /var/lib/kura-management-console; for file do sha256sum "$file"; done'
output = control.docker('run','--rm','--network','none','--user','console',
    '--label','org.yofc.kura.fixture=r204-readonly-observer','--entrypoint','/bin/sh',
    '--mount',f'type=volume,src={generation["volume"]},dst=/var/lib/kura-management-console,readonly,volume-nocopy',
    generation['image']['imageId'],'-ec',program,'probe',*paths)
for line in output.splitlines():
    digest, path = line.split(None,1)
    print('state',digest,path)
fence = json.loads(control.docker('run','--rm','--network','none','--user','console',
    '--label','org.yofc.kura.fixture=r204-readonly-observer','--entrypoint','/bin/cat',
    '--mount',f'type=volume,src={generation["volume"]},dst=/var/lib/kura-management-console,readonly,volume-nocopy',
    generation['image']['imageId'],'/var/lib/kura-management-console/.lifecycle/active.json'))
assert fence['operationId'] == sys.argv[1] and fence['phase'] == 'FROZEN'
Path('fence-after.json').write_text(json.dumps({'active':fence},indent=2)+'\n')
for row in subprocess.check_output(['docker','exec','r204-db','psql','-X','-v','ON_ERROR_STOP=1','-A','-t',
        '-U','console','-d','console','-c',
        "SELECT system_identifier FROM pg_control_system(); SELECT id,tenant_id,username,role,enabled FROM mgmt_users ORDER BY id; SELECT count(*) FROM pg_catalog.pg_tables WHERE schemaname='public'; SELECT count(*) FROM mgmt_task_crypto;"],text=True).splitlines():
    print('db',row)
PY
GUEST
cmp <(awk '/^(state|db) /' "$e/capture-before.txt") <(awk '/^(state|db) /' "$e/stopped-state-and-db.txt")
docker --context orbstack cp "$id:/srv/yofc-r204/fence-after.json" "$e/fence-after.json"
jq -S . "$e/fence-before.json" > "$r/private/fence-before.canonical"
jq -S . "$e/fence-after.json" > "$r/private/fence-after.canonical"
cmp "$r/private/fence-before.canonical" "$r/private/fence-after.canonical"
docker --context orbstack exec "$id" systemctl show "yofc-console-docker-maint-$op-stop.service" -p InvocationID -p ExecMainStatus -p NRestarts -p Result > "$e/original-stop-worker-unit.txt"
printf 'original-volume-identity-db-and-frozen-fence-after-normal-exit\t0\n' >> "$e/exit-codes.tsv"

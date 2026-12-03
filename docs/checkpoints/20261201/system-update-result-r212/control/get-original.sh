#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
e=$r/evidence
label=$1
case "$label" in unverified|verified|wrong-job) ;; *) exit 2;; esac
broker=$(cat "$e/broker-id")
d=(docker --context orbstack)
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}}' "$broker")" = 'running r212-system-update-result'
request=$(python3.12 - "$r" "$label" <<'PY'
from pathlib import Path
import json, sys, time, uuid
r=Path(sys.argv[1])
label=sys.argv[2]
job=int((r/'evidence/job').read_text())+(label=='wrong-job')
rid=f'r212-{label}-{uuid.uuid4().hex}'
with (r/f'private/lookup-{label}.json').open('x') as out:
    json.dump({'sentOn':int(time.time()*1000),'metrics':{'request.id':rid,'requester.client.id':'r212-requester',
                'dp.name':'r212-update','dp.version':'1.0','job.id':job,'dp.install.system.update':True}},out)
print(rid)
PY
)
"${d[@]}" cp "$r/private/lookup-$label.json" "$broker:/r212/lookup-$label.json"
"${d[@]}" exec -d "$broker" sh -ec '
    set -C
    exec mosquitto_sub -h r212-broker -p 8883 --cafile /r212/ca.crt -u r212-requester -P "$(cat /r212/requester.pin)" \
        -i "r212-sub-$1" -C 1 -W 30 -t "EDC/r212-account/r212-requester/DEPLOY-V2/REPLY/$1" \
        -F "$(printf "%%t\t%%p")" > "/r212/lookup-$2.out" 2>"/r212/lookup-$2.err"' sh "$request" "$label"
for i in {1..40}; do
    if "${d[@]}" logs "$broker" 2>&1 | grep -F "Sending SUBACK to r212-sub-$request" > "$e/lookup-$label-suback.log"; then break; fi
    sleep .25
done
test -s "$e/lookup-$label-suback.log"
"${d[@]}" exec "$broker" sh -ec '
    exec mosquitto_pub -h r212-broker -p 8883 --cafile /r212/ca.crt -u r212-requester -P "$(cat /r212/requester.pin)" \
        -q 1 -i "r212-pub-$1-get" -t EDC/r212-account/r212-gateway/DEPLOY-V2/GET/install/result -f "/r212/lookup-$1.json"' sh "$label"
for i in {1..35}; do
    if "${d[@]}" exec "$broker" test -s "/r212/lookup-$label.out"; then break; fi
    sleep .25
done
"${d[@]}" exec "$broker" cat "/r212/lookup-$label.out" > "$e/lookup-$label-wire.log"
python3.12 - "$e" "$label" <<'PY'
import json, sys
from pathlib import Path
e=Path(sys.argv[1])
stage=sys.argv[2]
m=json.loads((e/f'lookup-{stage}-wire.log').read_text().split('\t',1)[1])['metrics']
if stage=='wrong-job':
    assert m['response.code']==404,m
else:
    assert m['response.code']==200 and m['job.id']==int((e/'job').read_text()),m
    assert m['dp.install.status']=={'unverified':'UNKNOWN','verified':'COMPLETED'}[stage],m
print(json.dumps(m,sort_keys=True))
PY

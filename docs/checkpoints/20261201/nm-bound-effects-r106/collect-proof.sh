#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-bound-effects-r106-20261202
cd /srv/yofc-r106
test -z "$(dpkg --audit)"
test -z "$(dpkg --verify kura-management-agent kura-management-nm-observer)"
ip -j route show dev "$(cat primary)" | cmp - evidence/primary-pre-config.json
nm=org.freedesktop.NetworkManager
test "$(busctl --system get-property "$nm" /org/freedesktop/NetworkManager "$nm" Checkpoints)" = 'ao 0'
install -d -m700 evidence/public
cp evidence/installed-observer.json evidence/linux-lock.log evidence/public/
{
    pid=$(systemctl show -p MainPID --value kura-management-agent-v2.service)
    test "$(readlink "/proc/$pid/exe")" = /usr/bin/yofc-management-agent
    sha256sum /usr/bin/yofc-management-agent "/proc/$pid/exe"
    awk '/^Uid:|^NoNewPrivs:|^CapEff:|^CapBnd:/' "/proc/$pid/status"
    cat "/proc/$pid/cgroup"
} > evidence/public/installed-elf.txt
python3 - <<'PY'
import hashlib, json
from pathlib import Path
out=Path('evidence/public')
negative=Path('replaced-lock/nm')
raw=(negative/'transaction.json').read_bytes()
j=json.loads(raw)
assert j['state']=='CHECKPOINT_INTENT'
assert not j.get('rollbackDispatched') and not j.get('checkpointPath')
assert not list((negative/'receipts').iterdir())
op=j['operationId']
assert hashlib.sha256((negative/'intents'/f'{op}.json').read_bytes()).hexdigest()==j['intentSha256']
a=j['actionIntents']
assert len(a)==1 and a[0]['action']=='checkpoint'
assert hashlib.sha256((negative/'intents'/f'{op}.checkpoint.json').read_bytes()).hexdigest()==a[0]['sha256']
safe={key:j[key] for key in ('operationId','state','intentSha256','actionIntents')}
safe['originalJournalSha256']=hashlib.sha256(raw).hexdigest()
safe['checkpointPath']=None
safe['terminalReceiptPresent']=False
(out/'preserved-intent.json').write_text(json.dumps(safe,indent=2,sort_keys=True)+'\n')
positive=Path('positive/nm/history')
states=set()
for receipt in sorted(positive.glob('*.receipt.json')):
    raw=receipt.read_bytes()
    data=json.loads(raw)
    op=data['operationId']
    j=json.loads((positive/f'{op}.journal.json').read_bytes())
    assert j['operationId']==op and j['state']==data['state']
    assert hashlib.sha256(raw).hexdigest()==j['terminalReceiptSha256']
    assert hashlib.sha256((positive/f'{op}.intent.json').read_bytes()).hexdigest()==data['intentSha256']==j['intentSha256']
    states.add(data['state'])
    (out/receipt.name).write_bytes(raw)
assert states=={'COMMITTED','ROLLED_BACK'}
print('Confirmed two terminal receipts, preserved negative intent and unchanged primary routes.')
PY

import json
from pathlib import Path
client = Path("commissioning-probe.py").read_text().split("from time import sleep")[0]
exec(compile(client, "commissioning socket", "exec"))
op = Path('operation.id').read_text().strip()
src = call('network.nm.writer.execute', {'handoverOperationId': op, 'command': {'action': 'source'}})
print('source error', src.get('error'))
if 'result' in src:
    cur = src['result'].get('roleObservation', {})
    print('current roleObservation keys', sorted(cur)); print(json.dumps(cur.get('roles', cur), sort_keys=True)[:1500])
    print('interfaces', [(d['interface'], d.get('activeProfile') and d['activeProfile'].get('uuid')) for d in src['result']['source']['devices']])
lease = json.loads(Path(f'/var/lib/kura-management-nm-writer/nm-ownership/{op}.lease.json').read_text())
base = lease['baseline']
print('baseline keys', sorted(base))
print('baseline roles', json.dumps(base.get('roles', base.get('roleObservation')), sort_keys=True)[:1500])
rv = call('network.nm.writer.review', {'handoverOperationId': op})
r = rv.get('result', {}); print('review keys', sorted(r)[:30]); print({k: r[k] for k in ('state','ownership','preparationReady') if k in r})

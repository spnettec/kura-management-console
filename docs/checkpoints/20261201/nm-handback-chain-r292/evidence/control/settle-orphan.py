"""Settle the PREPARED transaction whose reply the fixture lost (no checkpoint was ever created): formal recover -> archive."""
import json
from pathlib import Path
client = Path("commissioning-probe.py").read_text().split("from time import sleep")[0]
exec(compile(client, "commissioning socket", "exec"))
op = Path("operation.id").read_text().strip()
def execute(action, **params):
    r = call('network.nm.writer.execute', {'handoverOperationId': op, 'command': {'action': action, **params}})
    with Path(f'orphan-{action}.raw').open('x') as f: f.write(json.dumps(r) + '\n')
    print(action, json.dumps(r)[:300], flush=True); return r
status = execute('status')
tx = status['result']['transaction']; assert tx['state'] == 'PREPARED', tx
assert execute('recover', operationId=tx['operationId'])['result'] == {'state': 'CANCELLED', 'action': 'cancelled'}
assert execute('status')['result']['transaction']['state'] == 'CANCELLED'
assert execute('archive', operationId=tx['operationId']).get('result', {}) == {}
assert not Path('/var/lib/kura-management-nm-writer/nm/transaction.json').exists()
print('Orphan PREPARED transaction cancelled and archived without any kernel effect')

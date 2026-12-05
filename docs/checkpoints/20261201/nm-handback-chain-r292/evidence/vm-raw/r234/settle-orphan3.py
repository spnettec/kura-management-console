import json
from pathlib import Path
client = Path("commissioning-probe.py").read_text().split("from time import sleep")[0]
exec(compile(client, "commissioning socket", "exec"))
op = Path("operation.id").read_text().strip()
def execute(action, **params):
    r = call('network.nm.writer.execute', {'handoverOperationId': op, 'command': {'action': action, **params}})
    print(action, json.dumps(r)[:300], flush=True); return r
status = execute('status')['result']['transaction']; assert status['state'] == 'CANCELLED', status
assert execute('archive', operationId=status['operationId']).get('result') == {}
assert execute('status')['result']['transaction'] is None and not Path('/var/lib/kura-management-nm-writer/nm/transaction.json').exists()
print('Orphan PREPARED transactions cancelled and archived without any kernel effect')

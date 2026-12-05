import json
from pathlib import Path
client = Path("commissioning-probe.py").read_text().split("from time import sleep")[0]
exec(compile(client, "commissioning socket", "exec"))
op = Path("operation.id").read_text().strip()
def execute(action, **params):
    import time; tag = time.strftime('%H%M%S')
    r = call('network.nm.writer.execute', {'handoverOperationId': op, 'command': {'action': action, **params}})
    print(action, json.dumps(r)[:400], flush=True); return r
status = execute('status')['result']['transaction']; assert status['state'] == 'PREPARED', status
assert execute('recover', operationId=status['operationId'])['result'] == {'state': 'CANCELLED', 'action': 'cancelled'}
assert execute('archive', operationId=status['operationId']).get('result') == {}
assert not Path('/var/lib/kura-management-nm-writer/nm/transaction.json').exists()
print('Orphan PREPARED transaction cancelled and archived without any kernel effect')

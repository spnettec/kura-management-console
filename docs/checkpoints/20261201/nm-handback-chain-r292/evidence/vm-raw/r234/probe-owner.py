import json, subprocess
from pathlib import Path
client = Path("commissioning-probe.py").read_text().split("from time import sleep")[0]
exec(compile(client, "commissioning socket", "exec"))
root = Path('/var/lib/kura-management-nm-writer')
j = json.loads((root/'nm-ownership/transaction.json').read_text()); print('journal', j.get('operationId'), j.get('state'))
op = Path('operation.id').read_text().strip()
for name in ('receipt', 'lease'):
    p = root/'nm-ownership'/f'{op}.{name}.json'; print(name, p.exists(), p.stat().st_size if p.exists() else '')
lease = json.loads((root/'nm-ownership'/f'{op}.lease.json').read_text())
print('lease keys', sorted(lease)); print('owner_proof', lease.get('ownerProof') and {k: (v if not isinstance(v, (dict, list)) else type(v).__name__) for k, v in lease['ownerProof'].items()})
print('review', {k: v for k, v in call('network.nm.writer.review', {'handoverOperationId': op}).get('result', {}).items() if k in ('state', 'ownership', 'operationId')})
print('execute prepare', json.dumps(call('network.nm.writer.execute', {'handoverOperationId': op, 'command': {'action': 'prepare'}}))[:300])

"""Enter a new ownership plan through the registered local Kura broker."""
import hashlib
from pathlib import Path
import subprocess
from time import sleep
import uuid

base = Path('/srv/yofc-r229')
root = Path('/var/lib/kura-management-nm-writer')
assert Path.cwd() == base / 'r234-gate-fix'
old = (base / 'operation.id').read_text().strip()
archive = root / 'nm-owner-history' / old
assert archive.is_dir() and (archive / 'complete.json').is_file()
source = (base / 'commissioning-probe.py').read_text().split('from time import sleep')[0]
exec(compile(source, 'commissioning socket', 'exec'))
method = 'network.nm.writer.handover'
for attempt in range(10):
    result = call(method, {'action':'review'})
    if result.get('error') not in {'NOT_FOUND','KURA_UNAVAILABLE'}:
        break
    sleep(1)
assert result.get('result', {}).get('state') == 'UNMANAGED', result.get('error', 'unexpected state')
with Path('fresh-review.json').open('x') as stream:
    json.dump(result, stream)
review = result['result']['preparationSource']
assert review['nativeSource']['sourceKind'] == 'legacy.native.source.v1'
digest = review['sourceDigest']
print('New review ready', digest, review['nativeSource']['selectedRuleCount'], flush=True)

# Keep the old operation from ever opening a new current template.
refused = call(method, {'action':'prepare','operationId':old,'sourceDigest':digest})
assert refused == {'error':'CONFLICT'}, refused
assert not (root / 'nm-template').exists()
print('Archived operation reuse refused before export', refused, flush=True)
operation = str(uuid.uuid4())
Path('operation.id').open('x').write(operation + '\n')
before = hashlib.sha256((archive / 'intent.json').read_bytes()).hexdigest()
response = call(method, {'action':'prepare','operationId':operation,'sourceDigest':digest})
with Path('prepare.raw').open('x') as stream:
    json.dump(response, stream)
if response.get('result', {}).get('state') != 'PREPARED':
    print('New prepare outcome', operation, response.get('error', 'unexpected state'), flush=True)
    raise SystemExit(2)
ready = response['result']
assert ready['operationId'] == operation
observed = call(method, {'action':'original','operationId':operation})
assert observed == {'result':{'schemaVersion':1, **ready}}
history = call(method, {'action':'original','operationId':old})
assert history.get('result', {}).get('state') == 'NM_OWNER_ARCHIVED', history.get('error', 'unexpected state')
assert before == hashlib.sha256((archive / 'intent.json').read_bytes()).hexdigest()
assert not Path('/etc/kura/network-owner-agent').exists()
assert not Path('/etc/kura/firewall-owner-agent').exists()
print('New original PREPARED and read back', operation, ready['sourceDigest'], flush=True)
print('Old owner archived and read back alongside new plan', history['result']['operationId'], flush=True)

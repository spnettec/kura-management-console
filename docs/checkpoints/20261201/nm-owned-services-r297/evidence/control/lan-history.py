from pathlib import Path
import hashlib
import json
import subprocess

assert Path('root').read_text().strip() == subprocess.check_output(['stat','-c','%d:%i','/'],text=True).strip()
for actor in ('dhcp','bind'):
    root = Path(f'/var/lib/kura-{actor}-service')
    operations = sorted(root.glob('*.intent'))
    assert operations, actor
    for intent in operations:
        result = intent.with_suffix('.result')
        delivered = intent.with_suffix('.delivered')
        original = json.loads(intent.read_bytes())
        terminal = json.loads(result.read_bytes())
        receipt = json.loads(delivered.read_bytes())
        assert original['request']['operationId'] == intent.stem == receipt['operationId']
        assert terminal['state'] == 'APPLIED', (actor, intent.name, terminal['state'])
        assert hashlib.sha256(result.read_bytes()).hexdigest() == receipt['resultSha256']
        assert hashlib.sha256(intent.read_bytes()).hexdigest() == terminal['intentSha256']
        print('OP', actor, intent.stem, original['request']['action'], terminal['state'], sep='\t')
        for entry in (intent, result, delivered):
            print(hashlib.sha256(entry.read_bytes()).hexdigest(),str(entry),sep='  ')
    mark = root / 'root.json'
    print(hashlib.sha256(mark.read_bytes()).hexdigest(), str(mark), sep='  ')

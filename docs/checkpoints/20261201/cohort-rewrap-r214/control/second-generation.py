"""Advance a proven two-key generation without querying any other Root."""
from importlib.util import spec_from_file_location,module_from_spec
import json
import os
from pathlib import Path
import sys

base=Path('/srv/yofc-r214')
spec=spec_from_file_location('lifecycle',base/'lifecycle.py')
lc=module_from_spec(spec)
spec.loader.exec_module(lc)
lc.exact_root()
os.umask(0o077)
first=json.loads((base/'publish-result.json').read_text())
first_baseline=json.loads((base/'baseline.json').read_text())
chosen=json.loads((base/'snapshot-gen2.json').read_text())
directory=base/'round2'
lc.root=directory
lc.client.FIXTURE=directory
lc.client.STATE=directory/'rotation.json'
old=first['activeKeySha256']
phase=sys.argv[1]
if phase=='publish':
    directory.mkdir(mode=0o700)
    assert lc.agent_state()==first_baseline['agent']
    assert lc.client.source()=={'keySha256':old,'ringSha256':first['ringSha256']}
    assert lc.client.sha(Path(chosen['path']))==chosen['sha256']
    assert chosen['generationKeySha256']==old
    baseline=first_baseline|{'snapshot':chosen['path'],'snapshotSha256':chosen['sha256']}
    lc.client.store('baseline.json',baseline)
    lc.client.prepare(lc.protocol)
    lc.client.publish(lc.protocol)
    lc.client.start(lc.protocol)
else:
    assert phase in ('provider','snapshot')
    lc.rewrap({'provider':'provider-store','snapshot':'snapshot'}[phase])
    if phase=='snapshot':
        result=json.loads((directory/'snapshot-verified.json').read_text())
        archived,actual=map(Path,(result['retained'],result['actual']))
        new=json.loads((directory/'publish-result.json').read_text())['activeKeySha256']
        assert archived.read_bytes().startswith(('KURA2.'+old+'.').encode())
        assert actual.read_bytes().startswith(('KURA2.'+new+'.').encode())
        print('Snapshot envelope now names the third active key; retained ciphertext names the second key.')

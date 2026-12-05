import json
from pathlib import Path
exec(compile(Path('commissioning-probe.py').read_text().split('from time import sleep')[0], 's', 'exec'))
print('before', json.dumps(call('remote.status'))[:200])
for params in ({"enabled": False}, {"enabled": "false"}):
    r = call('remote.set-enabled', params); print('set-enabled', params, json.dumps(r)[:200])
    if 'result' in r: break
print('after', json.dumps(call('remote.status'))[:200])
print('review', json.dumps(call('network.nm.writer.handover', {'action': 'review'}))[:160])

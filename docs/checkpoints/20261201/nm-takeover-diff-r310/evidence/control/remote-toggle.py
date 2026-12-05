import json
from pathlib import Path
exec(compile(Path('commissioning-probe.py').read_text().split('from time import sleep')[0], 's', 'exec'))
def review(tag): print(tag, json.dumps(call('network.nm.writer.handover', {'action': 'review'}))[:150], flush=True)
st = call('remote.status')['result']; print('remote before', {k: st[k] for k in ('enabled', 'bound', 'revision', 'connectionState')})
r = call('remote.set-enabled', {'expectedRevision': st['revision'], 'enabled': False}); print('set-enabled', json.dumps(r)[:300])
st = call('remote.status')['result']; print('remote after', {k: st[k] for k in ('enabled', 'bound', 'revision', 'connectionState')})
review('review(remote off)')

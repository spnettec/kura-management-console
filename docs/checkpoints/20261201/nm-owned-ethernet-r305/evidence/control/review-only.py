import json, sys
from pathlib import Path
exec(compile(Path('commissioning-probe.py').read_text().split('from time import sleep')[0], 's', 'exec'))
r = call('network.nm.writer.handover', {'action': 'review'})
print('observer', open('/etc/kura-management-nm-observer/config.json').read().strip(), '->', json.dumps(r)[:140], flush=True)

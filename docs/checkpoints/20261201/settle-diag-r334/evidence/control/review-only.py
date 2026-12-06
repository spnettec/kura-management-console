import json, sys
from pathlib import Path
import time
exec(compile(Path('commissioning-probe.py').read_text().split('from time import sleep')[0], 's', 'exec'))
r = call('network.nm.writer.handover', {'action': 'review'})
print(time.strftime('%H:%M:%S'), json.dumps(r, sort_keys=True), flush=True)

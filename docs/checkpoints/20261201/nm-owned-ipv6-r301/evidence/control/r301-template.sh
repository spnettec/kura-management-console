set -uo pipefail
cd /srv/yofc-r297
python3 - <<'PY'
import json
from pathlib import Path
exec(compile(Path('commissioning-probe.py').read_text().split('from time import sleep')[0], 'local writer', 'exec'))
h=call('network.nm.template.confirmed',{})
Path('r301-template-confirmed-header.raw').write_text(json.dumps(h)+'\n')
r=h.get('result',h); print({k:(v if k!='roles' else '...') for k,v in r.items()} if isinstance(r,dict) else h)
print('roles', json.dumps(r.get('roles',{}).get('interfaces') if isinstance(r,dict) else None))
PY
ls -la /var/lib/kura-management-nm-writer/nm-template/ | head; for f in /var/lib/kura-management-nm-writer/nm-template/*.json; do python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print(sys.argv[1].split('/')[-1], {k:d[k] for k in d if k in ('operationId','confirmedRevision','sourceRevision','schemaVersion','state')})" "$f"; done

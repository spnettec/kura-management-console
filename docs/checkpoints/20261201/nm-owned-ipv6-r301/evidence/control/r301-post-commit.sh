set -uo pipefail
cd /srv/yofc-r297
phase=r301refuse
echo "== writer review"; python3 - <<'PY'
import json, subprocess, uuid
from pathlib import Path
exec(compile(Path('commissioning-probe.py').read_text().split('from time import sleep')[0], 'local writer', 'exec'))
parent=Path('operation.id').read_text().strip()
review=call('network.nm.writer.review',{'handoverOperationId':parent})
print('ownership',review.get('result',{}).get('ownership'),'error',review.get('error'))
identity=Path('r301-ipv6-operation.id').read_text().strip()
for p in sorted(Path('/var/lib/kura-management-nm-writer').rglob(identity+'*')):
    print(p, p.stat().st_size, 'bytes')
hist=call('network.nm.writer.execute',{'handoverOperationId':parent,'command':{'action':'original','operationId':identity}})
Path('r301-ipv6-original-readback.raw').write_text(json.dumps(hist)+'\n')
r=hist.get('result',{}); print('original readback',{k:r.get(k) for k in ('state','operationId','nat','changes','interfaces','profiles') if k in r} or hist.get('error'))
PY
echo "== receipt"; f=$(find /var/lib/kura-management-nm-writer -name "$(cat r301-ipv6-operation.id).receipt.json" | head -1); echo "$f"; python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print({k:d[k] for k in d if k in ('state','operationId','changes','nat','confirmedAt','sourceDigest','candidateDigest')})" "$f" | cut -c1-900
echo "== confirmed nat"; f=$(find /var/lib/kura-management-nm-writer -name 'nat-confirmed.json' | head -1); echo "$f"; cat "$f" | cut -c1-400; echo
echo "== Core journal since the edit"; journalctl -u kura --no-pager --since "-8min" | grep -v -E 'gen_config_ini|duplicate' | grep -i -E 'nm|network|confirm|refus|reject|error|warn' | tail -12 | cut -c1-260
echo "refused=$(journalctl -b --no-pager | grep -c 'startup refused' || true) handover-refused=$(journalctl -b --no-pager | grep -c 'handover request refused' || true)"
echo "== Core network view of y289wan"; python3 - <<'PY'
import json
c,=(x for x in json.load(open('read-after-r301refuse.json'))['configs'] if x['pid']=='org.eclipse.kura.net.admin.NetworkConfigurationService')
print({k:v['value'] for k,v in c['properties'].items() if 'y289wan' in k and ('ip6' in k or 'ip4.status' in k or 'type' in k or 'wan' in k.lower())})
PY
echo "== agent journal"; journalctl -u kura-management-agent-v2 --no-pager --since "-8min" | grep -i -E 'nm|writer|confirm|COMMITTED|refus' | tail -8 | cut -c1-260

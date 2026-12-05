import json
from pathlib import Path
import subprocess, socket
base=Path('/srv/yofc-r297'); assert Path.cwd()==base
exec(compile(Path('commissioning-probe.py').read_text().split('from time import sleep')[0], 'local writer', 'exec'))
parent=Path('operation.id').read_text().strip()
prepare=json.loads(Path('r301-ipv6-prepare.raw').read_text())['result']
identity=str(__import__('uuid').UUID(prepare['operationId']))
def cp(): return subprocess.check_output(['busctl','--system','get-property','org.freedesktop.NetworkManager','/org/freedesktop/NetworkManager','org.freedesktop.NetworkManager','Checkpoints'],text=True).strip()
print('checkpoints before confirm',cp(),flush=True)
assert cp().startswith('ao 1 ')
value=call('network.nm.writer.execute',{'handoverOperationId':parent,'command':{'action':'confirm','operationId':identity,'token':prepare['token']}})
Path('r301-ipv6-confirm.raw').write_text(json.dumps(value)+'\n')
assert 'result' in value,value.get('error'); print('confirm',{k:value['result'][k] for k in ('state','operationId') if k in value['result']},flush=True)
assert value['result']['state']=='COMMITTED' and cp()=='ao 0'
archive=call('network.nm.writer.execute',{'handoverOperationId':parent,'command':{'action':'archive','operationId':identity}})
Path('r301-ipv6-archive.raw').write_text(json.dumps(archive)+'\n'); print('archive',archive.get('result',archive.get('error')),flush=True)

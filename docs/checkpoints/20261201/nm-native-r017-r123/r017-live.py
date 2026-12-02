"""Exercise the installed R017 stop gate with a real joint NM transaction."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import uuid

source = Path('delegated-live.py').read_text().split('assert PRIMARY != SECONDARY and ROOT.is_dir()')[0]
exec(compile(source, 'typed writer helpers', 'exec'))
assert Path('/proc/sys/kernel/random/boot_id').read_text().strip() == sys.argv[1]
assert PRIMARY != SECONDARY
assert Path(f'/sys/class/net/{SECONDARY}/address').read_text().strip() == sys.argv[2]
profile_uuid = output('nmcli', '-g', 'connection.uuid', 'connection', 'show', PROFILE)
assert output('nmcli', '-g', 'GENERAL.CON-UUID', 'device', 'show', SECONDARY) == profile_uuid
verify('192.0.2.13', 0)

installer = ('python3', '/usr/lib/kura-management-console/installer.py')
store = Path('/var/lib/yofc-gateway-maintenance')
initialization = Path('initialization.id').read_text().strip()
private = Path('evidence/r017-real')
private.mkdir(mode=0o700)
journal = ROOT / 'nm/transaction.json'
history = ROOT / 'nm/history'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def state(label):
    value = json.loads(output(*installer, 'agent-maintenance-state'))
    (private / f'{label}.json').write_text(json.dumps(value, sort_keys=True) + '\n')
    tx = value['review']['transactions']
    print(label, json.dumps({"canStop": value['canStop'], "active": value['active'],
          "networkManager": tx['networkManager'], "nmOwnership": tx['nmOwnership'],
          "remoteEnabled": value['review']['remoteEnabled'], "reviewSha256": value['reviewSha256']}), flush=True)
    return value

def live_state():
    names = ('NetworkManager.service', 'kura.service', 'kura-management-agent-v2.service')
    return output('systemctl', 'show', '-p', 'Id', '-p', 'MainPID', '-p', 'ActiveState', *names)

def identity_state():
    native = Path('/var/lib/kura-management-agent-runtime')
    return [sha(native / name) for name in ('results.sqlite', 'remote-management.json')]

clean = state('settled')
assert clean['canStop'] and clean['active'] is None, clean['review']['transactions']
assert clean['review']['transactions']['networkManager'] in ('ABSENT', 'SETTLED')
assert clean['review']['transactions']['nmOwnership'] == 'SETTLED'
assert clean['review']['remoteEnabled'] is False
assert not journal.exists()

s = writer('r017-source','source')
prepared = writer('r017-prepare', 'prepare', proposal={
      "sourceDigest": s['sourceDigest'], "confirmSeconds": 150,
      "changes":[{"interface":SECONDARY,"ipv4":{"method":"manual",
          "addresses":[{"address":"192.0.2.14","prefix":24}],"gateway":None,"dns":[],
          "ignoreAutoDns":True,"ignoreAutoRoutes":True,"wanPriority":None}}]})
op = prepared['operationId']
token = prepared['token']
assert prepared['state'] == 'PREPARED'
assert writer('r017-apply','apply',operationId=op)['state'] == 'WAIT_CONFIRM'
verify('192.0.2.14', 1)

before = [live_state(), identity_state(), sha(journal), sha(ROOT / 'nm/intents' / f'{op}.json')]
pending = state('pending')
assert not pending['canStop'] and pending['active'] is None
assert pending['review']['transactions']['networkManager'] == 'PENDING'
assert pending['review']['transactions']['nmOwnership'] == 'SETTLED'
assert pending['review']['remoteEnabled'] is False
assert token not in json.dumps(pending)
assert pending['reviewSha256'] != clean['reviewSha256']
for label, review in [('settled', clean), ('pending', pending)]:
    request = str(uuid.uuid4())
    rejected = subprocess.run([*installer, 'agent-maintenance-stop', '--operation', request,
        '--initialization', initialization, '--review', review['reviewSha256']],
        capture_output=True, text=True, timeout=22)
    print('R017 stop', label, rejected.returncode, request, rejected.stderr.strip(), flush=True)
    assert rejected.returncode == 1
    assert not (store / 'operations' / f'{request}.json').exists()
    assert before == [live_state(), identity_state(), sha(journal), sha(ROOT / 'nm/intents' / f'{op}.json')]
    verify('192.0.2.14', 1)
    assert output(*installer, 'agent-maintenance-active') == 'null'

assert writer('r017-rollback','rollback',operationId=op,token=token)['state'] == 'ROLLED_BACK'
verify('192.0.2.13', 0)
writer('r017-archive','archive',operationId=op)
assert not journal.exists()
assert (history / f'{op}.receipt.json').is_file()
after = state('archived')
assert after['canStop'] and after['active'] is None
print('Stable service PIDs, execution store, remote decision and original intent across both R017 refusals', flush=True)

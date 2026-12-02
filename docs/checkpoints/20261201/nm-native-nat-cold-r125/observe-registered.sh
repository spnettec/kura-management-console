#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-nat-r124-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = "$1"
test "$(sha256sum /etc/machine-id | cut -d ' ' -f1)" = "$2"
test "$(stat -c '%d:%i' /)" = 2050:2
cd /srv/yofc-r124
test "$(stat -c '%d:%i' /var/lib/kura-management-nm-writer)" = 2050:2884875
printf 'Registered-state cold boot %s\n' "$1"
runuser --user root --group kura-management -- /usr/bin/yofc-management-agent native-nm-firewall-boot check-core
python3 -B - <<'PY'
from pathlib import Path
import hashlib
import time

helpers = Path('delegated-live.py').read_text().split('assert PRIMARY != SECONDARY and ROOT.is_dir()')[0]
exec(compile(helpers, 'typed writer helpers', 'exec'))
assert HANDOVER == '8bb43147-4c86-47ed-9205-ae7fcf3ca30d'
confirmed = 'a5fb502d-13d2-4c91-a2b0-0eb362bce589'
rolled_back = '052f8f6d-946c-48a8-a3fa-f6a178eda1c9'
store = ROOT / 'nm'
active = store / 'transaction.json'
marker = store / 'nat-confirmed.json'
protected = {
    ROOT / 'nm-ownership' / f'{HANDOVER}.lease.json':'867928ecd8709bfeceafb0ecb07a76b30a00db27f8e80cfbf83757bbb829a5bf',
    marker:'68c285639e0b64eb791c5e78982f822efcbc2f5c98d7f5dfa1c7fd54f3823738',
    store / 'history' / f'{confirmed}.receipt.json':'516d6f24acb8aedc9a3e72cb32435705801498805cdf3728d1a4501018025597',
    store / 'history' / f'{rolled_back}.receipt.json':'abab179f0c4fcb48762bfc00d48a408c45262a0576b90ed5dfb67452a28cb9ae',
}
wan = Path('wan').read_text().strip()
assert PRIMARY not in (SECONDARY, wan) and SECONDARY != wan
assert Path('/proc/sys/net/ipv4/ip_forward').read_text().strip() == '1'
profile_uuid = Path('lan.profile').read_text().strip()

def invariant():
    assert not active.exists()
    assert all(hashlib.sha256(path.read_bytes()).hexdigest() == digest for path, digest in protected.items())
    raw = subprocess.run(['nft', '-j', 'list', 'table', 'inet', 'yofc_nm'], capture_output=True, text=True)
    assert raw.returncode != 0 and 'No such file' in raw.stderr
    verify('192.0.2.12', 0)
    assert output('nmcli', '-g', 'GENERAL.CON-UUID', 'device', 'show', wan) == Path('wan.profile').read_text().strip()
    assert output('nmcli', '-g', 'IP4.ADDRESS', 'device', 'show', wan) == '198.51.100.10/24'

invariant()
for _ in range(40):
    result = local('agent.status', None).get('result', {})
    if result.get('agentAvailable') and result.get('kuraAvailable'):
        break
    time.sleep(1)
else:
    raise AssertionError('actual Core registration did not become available')
main = int(output('systemctl','show','-P','MainPID','kura.service'))
assert Path(f'/proc/{main}/exe').readlink().name == 'java'
assert str(Path(f'/proc/{main}/fd/9').readlink()) == '/run/kura-key-service/writers/lease.lock'
assert local('remote.status', None)['result']['enabled'] is False
print('Current registered legal Core Main', main, 'and non-root Agent, remote disabled', flush=True)
review = local('network.nm.writer.review', {'handoverOperationId': HANDOVER})
print('Read-only broker review', review.get('error'), review.get('result', {}).get('ownership'), flush=True)
source = local('network.nm.writer.execute', {'handoverOperationId': HANDOVER, 'command': {'action': 'source'}})
print('Read-only broker source', source.get('error'), source.get('result', {}).get('sourceDigest'), flush=True)
invariant()
if 'result' not in source:
    assert source.get('error') == 'CONFLICT', source.get('error')
    print('Current registered writer refuses its source while confirmed NAT is absent', flush=True)
else:
    request = {'handoverOperationId': HANDOVER, 'command': {'action':'prepare', 'proposal': {
        'sourceDigest': source['result']['sourceDigest'], 'confirmSeconds': 90,
        'nat': {'wan':wan, 'lan':[SECONDARY]},
        'changes':[{'interface':SECONDARY, 'ipv4':{'method':'manual',
            'addresses':[{'address':'192.0.2.15','prefix':24}], 'gateway':None,'dns':[],
            'ignoreAutoDns':True,'ignoreAutoRoutes':True,'wanPriority':None}}]}}}
    outcome = local('network.nm.writer.execute', request)
    print('Fresh valid proposal while owned NAT is absent', outcome.get('error'), flush=True)
    assert outcome.get('error') == 'CONFLICT' and 'result' not in outcome, outcome.get('error')
    invariant()
print('Original NAT marker and both receipts, current profiles and route, no active transaction or new checkpoint', flush=True)
PY

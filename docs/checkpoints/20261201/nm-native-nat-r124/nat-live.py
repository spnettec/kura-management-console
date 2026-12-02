"""Prove the installed writer's original-role NAT transaction against the live kernel."""
import hashlib
from pathlib import Path
import sys

helpers = Path('delegated-live.py').read_text().split('assert PRIMARY != SECONDARY and ROOT.is_dir()')[0]
exec(compile(helpers, 'typed writer helpers', 'exec'))
WAN = Path('wan').read_text().strip()
assert PRIMARY not in (SECONDARY, WAN) and SECONDARY != WAN
assert Path('/proc/sys/kernel/random/boot_id').read_text().strip() == sys.argv[1]
assert Path(f'/sys/class/net/{SECONDARY}/address').read_text().strip() == sys.argv[2]
assert Path(f'/sys/class/net/{WAN}/address').read_text().strip() == sys.argv[3]
assert Path('/proc/sys/net/ipv4/ip_forward').read_text().strip() == '1'
assert local('remote.status', None)['result']['enabled'] is False
review = local('network.nm.writer.review', {'handoverOperationId': HANDOVER})
assert review.get('result', {}).get('ownership') == 'CURRENT_CORE_VERIFIED', review
profile_uuid = Path('lan.profile').read_text().strip()
wan_uuid = Path('wan.profile').read_text().strip()
store = ROOT / 'nm'
active = store / 'transaction.json'
marker = store / 'nat-confirmed.json'
history = store / 'history'
lease = ROOT / 'nm-ownership' / f'{HANDOVER}.lease.json'
proof = Path('evidence/nat-live')
proof.mkdir(mode=0o700)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def original_rules():
    rows = json.loads(output('nft', '-j', '-a', '-p', 'list', 'ruleset'))['nftables']
    return [normalize(row) for row in rows if 'metainfo' not in row and not is_owned_table(row)]


def normalize(value):
    if isinstance(value, list):
        return [normalize(row) for row in value]
    if isinstance(value, dict):
        return {key: normalize(data) for key, data in value.items() if key not in ('packets', 'bytes')}
    return value


def is_owned_table(row):
    for kind, value in row.items():
        if value.get('family') == 'inet' and (value.get('table') == 'yofc_nm'
                or (kind == 'table' and value.get('name') == 'yofc_nm')):
            return True
    return False


def inspect_table(label, expected):
    raw = subprocess.run(['nft', '-j', '-a', '-p', 'list', 'table', 'inet', 'yofc_nm'],
                         text=True, capture_output=True, check=False)
    if not expected:
        assert raw.returncode != 0 and 'No such file' in raw.stderr, (label, raw.returncode)
        print(label, 'owned inet NAT table absent', flush=True)
        return
    assert raw.returncode == 0, (label, raw.stderr)
    value = json.loads(raw.stdout)
    (proof / f'{label}.json').write_text(json.dumps(value, sort_keys=True) + '\n')
    rows = value['nftables']
    table, = [r['table'] for r in rows if 'table' in r]
    chain, = [r['chain'] for r in rows if 'chain' in r]
    rule, = [r['rule'] for r in rows if 'rule' in r]
    assert table['family'] == 'inet' and table['name'] == 'yofc_nm'
    assert (chain['name'], chain['type'], chain['hook'], chain['prio'], chain['policy']) == (
        'postrouting', 'nat', 'postrouting', 100, 'accept')
    assert rule['comment'] == 'yofc nm auto'
    assert rule['expr'] == [{'match': {'op': '==', 'left': {'meta': {'key': 'iifname'}}, 'right': SECONDARY}},
                            {'match': {'op': '==', 'left': {'meta': {'key': 'oifname'}}, 'right': WAN}},
                            {'masquerade': None}], rule['expr']
    print(label, 'live automatic NAT', SECONDARY, '->', WAN, 'rule', rule['handle'], flush=True)


def address(label, base, checkpoint):
    verify(base, checkpoint)
    assert output('nmcli', '-g', 'GENERAL.CON-UUID', 'device', 'show', WAN) == wan_uuid
    assert output('nmcli', '-g', 'IP4.ADDRESS', 'device', 'show', WAN) == '198.51.100.10/24'
    assert original_rules() == baseline, label
    assert sha(lease) == original_lease


def proposal(digest, ip, nat):
    return {'sourceDigest': digest, 'confirmSeconds': 150, 'nat': nat,
            'changes': [{'interface': SECONDARY, 'ipv4': {'method': 'manual',
                'addresses': [{'address': ip, 'prefix': 24}], 'gateway': None, 'dns': [],
                'ignoreAutoDns': True, 'ignoreAutoRoutes': True, 'wanPriority': None}}]}


baseline = original_rules()
original_lease = sha(lease)
assert any(row.get('rule', {}).get('table') == 'nat' for row in baseline)
assert not any((active.exists(), marker.exists()))
address('baseline', '192.0.2.10', 0)
inspect_table('baseline', False)
source = writer('nat-source', 'source')
reversed_nat = {'wan': SECONDARY, 'lan': [WAN]}
request = {'handoverOperationId': HANDOVER, 'command': {'action': 'prepare',
           'proposal': proposal(source['sourceDigest'], '192.0.2.11', reversed_nat)}}
rejected = local('network.nm.writer.execute', request)
print('Reversed role proposal', rejected.get('error'), flush=True)
assert rejected.get('error') == 'FORBIDDEN'
assert not active.exists() and not marker.exists()
address('reversed-refusal', '192.0.2.10', 0)
inspect_table('reversed-refusal', False)

nat = {'wan': WAN, 'lan': [SECONDARY]}
for decision, expected, candidate, final_ip in [('rollback', 'ROLLED_BACK', '192.0.2.11', '192.0.2.10'),
                                               ('confirm', 'COMMITTED', '192.0.2.12', '192.0.2.12')]:
    source = writer(f'nat-{decision}-source', 'source')
    prepared = writer(f'nat-{decision}-prepare', 'prepare', proposal=proposal(source['sourceDigest'], candidate, nat))
    op = prepared['operationId']
    assert prepared['state'] == 'PREPARED'
    assert writer(f'nat-{decision}-apply', 'apply', operationId=op)['state'] == 'WAIT_CONFIRM'
    address(f'{decision}-pending', candidate, 1)
    inspect_table(f'{decision}-pending', True)
    assert not marker.exists()
    settled = writer(f'nat-{decision}', decision, operationId=op, token=prepared['token'])
    assert settled['state'] == expected
    address(f'{decision}-settled', final_ip, 0)
    inspect_table(f'{decision}-settled', decision == 'confirm')
    writer(f'nat-{decision}-archive', 'archive', operationId=op)
    assert not active.exists()
    receipt = history / f'{op}.receipt.json'
    print('Original NAT operation', op, expected, 'receipt SHA-256', sha(receipt), flush=True)
    if decision == 'confirm':
        owner = json.loads(marker.read_text())
        assert owner['operation_id'] == op and owner['receipt_sha256'] == sha(receipt) and owner['nat'] == nat
        print('Confirmed NAT pointer SHA-256', sha(marker), 'original handover SHA-256', original_lease, flush=True)
    else:
        assert not marker.exists()

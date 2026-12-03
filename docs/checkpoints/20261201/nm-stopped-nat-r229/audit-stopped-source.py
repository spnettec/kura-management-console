"""Compare the confirmed original firewall with the current kernel without changing it."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import subprocess


def run(*args):
    return subprocess.check_output(args, text=True).strip()


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'))


def entries(rows):
    objects = []
    chains = defaultdict(list)
    for item in rows:
        kind, = item
        body = item[kind]
        if kind == 'metainfo':
            continue
        if kind == 'rule':
            key = (body['family'], body['table'], body['chain'])
            row = body.copy()
            row['expr'] = [({'counter': {'bytes': 0, 'packets': 0}}
                            if isinstance(expr.get('counter'), dict) else expr)
                           for expr in body['expr']]
            chains[key].append(compact(row))
        else:
            objects.append((body['family'], body['name'] if kind == 'table' else body['table'],
                            kind, compact(body)))
    return sorted(objects), dict(chains)


assert Path.cwd() == Path('/srv/yofc-r229')
assert Path('root').read_text().strip() == run('stat', '-c', '%d:%i', '/')
assert Path('boot.id').read_bytes() == Path('/proc/sys/kernel/random/boot_id').read_bytes()
writer = Path('/var/lib/kura-management-nm-writer')
operation = Path('operation.id').read_text().strip()
edit = Path('matrix-operation.id').read_text().strip()
original = json.loads((writer / 'firewall/imported-confirmed.json').read_bytes())
assert original['nativeEpoch']['bootId'] == Path('boot.id').read_text().strip()
assert original['operationId'] == operation
assert not (writer / 'firewall/confirmed.json').exists()
want_objects, want_chains = entries(original['kernel']['nftables'])
live = json.loads(run('nft', '-j', '-a', '-p', 'list', 'ruleset'))
actual_objects, actual_chains = entries(live['nftables'])
assert want_objects == [row for row in actual_objects if row[:2] != ('inet', 'yofc_nm')]
extra_objects = [row[:3] for row in actual_objects if row[:2] == ('inet', 'yofc_nm')]
assert sorted(extra_objects) == [('inet', 'yofc_nm', 'chain'), ('inet', 'yofc_nm', 'table')]
extra_keys = [key for key in actual_chains if key[:2] == ('inet', 'yofc_nm')]
assert len(extra_keys) == 1
nat_rule, = map(json.loads, actual_chains.pop(extra_keys[0]))
assert actual_chains == want_chains
assert nat_rule['comment'] == 'yofc nm auto' and nat_rule['expr'][-1] == {'masquerade': None}
assert [item['match']['right'] for item in nat_rule['expr'][:-1]] == ['y229lan4', 'y229wan']
confirmed = json.loads((writer / 'nm/nat-confirmed.json').read_bytes())
receipt = writer / 'nm/history' / f'{edit}.receipt.json'
assert confirmed['operationId'] == edit and confirmed['receiptSha256'] == hashlib.sha256(receipt.read_bytes()).hexdigest()
assert confirmed['nat'] == {'schemaVersion': 2, 'pairs': [{'lan': 'y229lan4', 'wan': 'y229wan'}]}
assert run('systemctl', 'show', '-P', 'MainPID', 'kura.service') == '0'
assert not list((writer / 'nm-ownership').glob('*retirement*.json'))
assert not (writer / 'nm/transaction.json').exists()
assert not (Path('/var/lib/kura-key-service/nm-handbacks') / operation).exists()
assert not Path('/var/lib/kura-recovery-launch/selection.json').exists()
print(f'Original native declarations {len(want_objects)} and ordered rules {sum(map(len, want_chains.values()))} match, ignoring only packet counters')
print('Only additional kernel objects are inet yofc_nm table, one chain, and the archived operation’s single MASQUERADE rule')
print(f'Original confirmed kernel generation {original["kernel"]["kernelGeneration"]}, edit {edit}, receipt {confirmed["receiptSha256"]}')
print('Original Root, original boot, no in-flight NM or retirement, no publication or Main selection')

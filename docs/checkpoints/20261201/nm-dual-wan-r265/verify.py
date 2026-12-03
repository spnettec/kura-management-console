"""Cold-check the recorded routes, UDP exchanges, and preserved files."""
import json
from pathlib import Path

evidence = Path(__file__).resolve().parent / 'evidence'
cases = {
    'all-primary': ('wan1', '198.51.100.1', '2001:db8:265:2::1'),
    'all-backup': ('wan2', '198.51.100.65', '2001:db8:265:3::1'),
    'all-recovered-after-address-ready': ('wan1', '198.51.100.1', '2001:db8:265:2::1'),
    'mixed-primary': ('wan1', '198.51.100.1', '2001:db8:265:1::10'),
    'mixed-backup': ('wan2', '192.0.2.10', '2001:db8:265:3::1'),
    'mixed-recovered': ('wan1', '198.51.100.1', '2001:db8:265:1::10'),
    'rollback-real-primary': ('wan1', '198.51.100.1', '2001:db8:265:2::1'),
}
exits = dict(line.split('\t') for line in (evidence/'r265-exit-codes.tsv').read_text().splitlines())
for name, (wan, ipv4, ipv6) in cases.items():
    assert exits[name] == '0'
    rows = [json.loads(line) for line in (evidence/f'r265-{name}.log').read_text().splitlines()]
    routes = {row['family']: row['route']['dev'] for row in rows if 'route' in row}
    assert routes == {4: 'y265'+wan, 6: 'y265'+wan}
    received = {row['family']: (row['source'],row['sha256']) for row in rows if row.get('echoed')}
    replies = {row['family']: row['sha256'] for row in rows if row.get('echoVerified')}
    for family, source in ((4,ipv4),(6,ipv6)):
        assert received[family] == (source,replies[family])
    assert {row['wan'] for row in rows if row.get('packets') == 0} == {'wan1','wan2'} - {wan}

original = (evidence/'r265-snapshot-before-failover.log').read_bytes()
assert original == (evidence/'r265-snapshot-after-failover.log').read_bytes()
sha,path = (evidence/'r265-rollback-origin.tsv').read_text().split()
assert (sha,path) in [tuple(line.split()) for line in original.decode().splitlines() if 'snapshot_' in line]
cold = (evidence/'r265-cold-material.log').read_text().splitlines()
assert cold[0].endswith(' exited 0 false []')
assert len(cold) == 51 and f'{sha} {path}' in cold
assert exits['rollback-original-file'] == exits['cold-material'] == '0'
old = json.loads((evidence/'r264-original-pending-state.json').read_bytes())
assert old['operationId'] in (evidence/'r264-firewall-original-fence.log').read_text()
assert (evidence/'r264-cold-pending.sha256').read_text().split()[1] in (evidence/'r264-firewall-original-files.log').read_text()
print('R265: 14 verified UDP exchanges, original snapshot and 50 cold-verified files; R264 pending retained')

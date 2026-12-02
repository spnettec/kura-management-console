"""Verify the de-identified release and stop-denial evidence."""
import json
from pathlib import Path
import uuid

root = Path(__file__).parent


def read(name):
    return json.loads((root / name).read_text())


clean, pending, browser = [read(name) for name in ('clean.json', 'pending.json', 'browser.json')]
assert clean['review']['initializationId'] == pending['review']['initializationId'] == browser['initializationId']
assert clean['canStop'] and not pending['canStop']
assert clean['active'] is None and pending['active'] is None
assert clean['review']['executions'] == pending['review']['executions'] == {}
assert clean['review']['remoteEnabled'] is pending['review']['remoteEnabled'] is False
assert clean['review']['transactions']['networkManager'] == 'ABSENT'
assert pending['review']['transactions']['networkManager'] == 'PENDING'
assert pending['review']['transactions']['nmOwnership'] == 'ABSENT'
assert clean['reviewSha256'] != pending['reviewSha256']
assert browser['stopDisabled']
assert 'NetworkManager coordination · PENDING' in browser['details']
assert (root / 'before.txt').read_bytes() == (root / 'after.txt').read_bytes()
assert 'Original stop' not in browser['status']
fixture = uuid.UUID((root / 'fixture.id').read_text().strip())
assert str(fixture) in (root / 'fixture.sha256').read_text()
denials = [line.split('\t') for line in (root / 'refused.tsv').read_text().splitlines()]
assert [(stage, code) for stage, code, _ in denials] == [('clean', '1'), ('pending', '1')]
assert len({fixture, *(uuid.UUID(operation) for _, _, operation in denials)}) == 3
print('R93 installed stop refused both before and after refreshing the review; services and source preserved')

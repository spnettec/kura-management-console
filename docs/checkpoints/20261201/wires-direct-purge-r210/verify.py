"""Verify the saved R210 acceptance receipts without starting the fixture."""
import csv
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parent
def read(path):
    return (root / path).read_text()

with (root/'exit-codes.tsv').open() as stream:
    codes = dict(csv.reader(stream, delimiter='\t'))
for label in (
    'create', 'stage', 'install', 'observer-qualified', 'baseline', 'interrupt',
    'poweroff-interrupted', 'cold-same-container', 'cold-before-resume',
    'resume-original-purge', 'absent-main', 'observer-absent', 'reinstall-original',
    'restored-main', 'observer-restored', 'final-live', 'paired-installed',
    'loaded-class-match', 'poweroff-final-confirmed', 'preserved',
):
    assert codes[label] == '0', label
assert codes['observer-seed'] == codes['observer-seed-recovered'] == '7'
assert codes['poweroff-final'] == '1'
assert 'installed-direct-purge-held-lock=1' in read('interrupt.log')
for stage in ('interrupt.log', 'cold-before-resume.log'):
    assert 'Wires=purge ok half-installed' in read(stage)
    assert 'Registry=networking,management-ui,deployment,wires,testing-r210' in read(stage)
receipt = read('cold-before-resume.log')
bus = re.findall(r'"data":\["([0-9a-f]+)"\]', receipt)
assert len(bus) == 2 and bus[0] != bus[1]
assert 'same-root-dpkg-purge-resume=0' in read('resume-original-purge.log')
assert 'Registry=networking,management-ui,deployment,testing-r210' in read('resume-original-purge.log')
assert 'same-root-original-dpkg-install=0' in read('reinstall-original.log')
assert 'Wires=install ok installed' in read('reinstall-original.log')
assert 'Registry=networking,management-ui,deployment,testing-r210,wires' in read('reinstall-original.log')
for stage in ('baseline.log', 'interrupt.log', 'cold-before-resume.log', 'resume-original-purge.log', 'reinstall-original.log', 'final-live.log'):
    assert '"currentReadiness": "READY"' in read(stage)
    assert '527ec057-8742-4427-9b5d-de36a1273e41' in read(stage)
snapshots = []
for stage in ('qualified', 'absent', 'restored'):
    content = read(f'observer-{stage}.log')
    assert 'validator=accept-valid/reject-invalid location=initial@reference:file:../kura/plugins/4s/' in content
    assert 'snapshot=1796307056136' in content
    snapshots.append(re.findall(r'^saved=.*$', content, re.M))
    if stage == 'absent':
        assert content.count('receiver-absent=r210-script-') == 2
    else:
        assert 'filter-input=41 output=42' in content
        assert 'conditional-input=41 result=false' in content
        assert 'conditional-input=42 result=true' in content
        assert content.count(' engine-class=org.eclipse.kura.script.wire.WireScriptEngine ') == 2
        for row in read('loaded-class-match.log').splitlines():
            if row.startswith('CLASS '):
                assert row.split()[1] in content
assert snapshots[0] == snapshots[1] == snapshots[2] and len(snapshots[0]) == 2
assert read('paired-installed.log').count('PAYLOAD\t') == 265
for state_file in ('interrupted-state.json', 'final-state.json'):
    status = json.loads(read(state_file))
    assert status['Status'] == 'exited' and status['Pid'] == 0 and not status['OOMKilled']
cold = r'^COLD-SHA .+$'
a = re.findall(cold, read('poweroff-interrupted.log'), re.M)
b = re.findall(cold, read('poweroff-final-confirmed.log'), re.M)
assert len(a) == 10 and a == b
assert read('protected-before.txt') == read('protected-after.txt')
print('R210: 265 installed payloads, 3 class hashes, and 10 cold originals verified.')

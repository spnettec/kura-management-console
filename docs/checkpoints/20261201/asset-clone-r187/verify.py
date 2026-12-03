"""Verify the archived R187 browser, package, configuration and OPC UA receipts."""
import ast
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / (name + '.json')).read_text())


def channels(name):
    with (HERE / (name + '.csv')).open(newline='') as stream:
        return {row['name']: row for row in csv.DictReader(stream)}


def writes(report, prefix):
    return [(entry['method'], entry['status'], entry['outcome']) for entry in report['requests']
            if entry['method'].startswith(prefix)]


source = channels('source-channels')
target = channels('target-channels')
assert set(source) == {'sample187', 'readonly187'}
assert set(target) == {'sample187', 'local187'}
assert (source['sample187']['node.id'], source['sample187']['type']) == ('sample', 'READ_WRITE')
assert (target['sample187']['node.id'], target['sample187']['type']) == ('alternate', 'READ')
merged = dict(source, local187=target['local187'])
assert channels('merged-target') == channels('replaced-target') == merged
assert source == channels('fixed-source-after-clone') == channels('fixed-replaced-target')
assert writes(read('replace-target-zh'), 'update') == [('updateDriverOrAssetConfiguration', 200, 'OK')]
assert not read('write-target').get('pass') and not read('write-target')['actions']
assert writes(read('replace-target-zh-retry1'), 'update') == [('updateAssetConfiguration', 200, 'OK')]
assert writes(read('write-target-retry1'), 'write') == [('write', 200, 'OK')]

old = read('history-after-replace-first')
new = read('history-after-restart')
assert len(old) == len(new) == 9 and old[1:] == new[:-1]
source_pid, target_pid = 'r187-asset-source', 'r187-asset-target'
old_cfg, new_cfg = old[-1]['configurations'], new[-1]['configurations']
assert all(new_cfg[pid] == old_cfg[pid] for pid in new_cfg if pid != target_pid)
assert any(key.startswith('local187#') for key in old_cfg[target_pid])
assert {key: val for key, val in new_cfg[target_pid].items() if not key.startswith('local187#')} == {
    key: val for key, val in old_cfg[target_pid].items() if not key.startswith('local187#')}
assert all(not val['values'] for key, val in new_cfg[target_pid].items() if key.startswith('local187#'))

before = read('peer-before')
assert before == {'source': {'sample': 18711, 'readOnly': 18712, 'alternate': 18713},
                  'target': {'sample': 18731, 'readOnly': 18732, 'alternate': 18733}}
assert read('peer-after') == read('peer-after-restart') == dict(before, target=dict(before['target'], sample=18777))
for side, sample in [('source', 18711), ('target', 18777)]:
    result = read(f'read-{side}-zh')
    assert result['pass'] and not result['actions']
    assert result['values'] == {'sample': sample, 'readOnly': before[side]['readOnly']}

summary = (HERE / 'selected-installed-payload.txt').read_text().splitlines()
assert sum(ast.literal_eval(next(line.split('\t', 1)[1] for line in summary if line.startswith('TOTALS\t'))).values()) == 279
codes = dict(line.split() for line in (HERE / 'exit-codes.tsv').read_text().splitlines())
for stage in ('gwt-reactor', 'package-upgrade', 'package-payload-and-continuity',
              'browser-replace-target-zh-retry1', 'browser-verify-source-csv-retry1',
              'browser-write-target-retry1', 'main-restart-and-snapshot', 'readback-and-payload', 'park'):
    assert codes[stage] == '0', stage
print('R187 receipts verified')

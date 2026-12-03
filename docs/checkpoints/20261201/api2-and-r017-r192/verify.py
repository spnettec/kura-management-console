"""Verify R192 API2 and R017 evidence from the cold archive."""
import json
from pathlib import Path


base = Path(__file__).resolve().parent


def rows(name):
    return [line.split('\t') for line in (base / name).read_text().splitlines()]


inputs = rows('input-pins-all.tsv')
assert len({row[0] for row in inputs}) == 13
dp_inputs = rows('dp-inputs.tsv')
assert len(dp_inputs) == 8 and len({row[1] for row in dp_inputs}) == 1
archives = rows('payloads-all.tsv')
assert len([row for row in archives if row[0] == 'DEB']) == 13
payloads = [row for row in archives if row[0] == 'JAR']
assert len(payloads) == 281 and len({row[-1] for row in payloads}) == 279
wires = [row for row in rows('current-wiring-dp.tsv') if row[0] == 'WIRE']
assert len(wires) == 43
assert len({row[1] for row in wires}) == 34
assert all(row[3:] == ['org.eclipse.kura.api', '2.0.0'] for row in wires)
assert len([row for row in wires if row[1].startswith('com.yofc.iot.')]) == 7
assert len({row[1] for row in wires if row[1].startswith('com.yofc.iot.')}) == 4
assert {row[2] for row in wires} == {'org.eclipse.kura.' + name for name in ('channel', 'comm', 'driver', 'message')}
assert len([row for row in rows('current-wiring-dp.tsv') if row[0].startswith('PROBE ')]) == 3
messages = rows('current-message-bytecode.tsv')
assert len(messages) == 21 and sum(int(row[4]) for row in messages if row[2] == 'import') == 19267
assert sum(int(row[4]) for row in messages if row[2] == 'export') == 598
historic, current = rows('api-tree-hash.txt')
assert historic == current and len(current[0]) == 40
source = {tuple(row[2:4]) for row in rows('current-source-factories.tsv')}
delivered = {tuple(row[2:4]) for row in rows('artifact-factories.tsv')}
installed = {tuple(row[1:3]) for row in rows('r192-installed-factories.tsv')}
assert len(source) == len(delivered) == 11 and source == delivered
assert len(installed) == 8 and installed < delivered
checks = rows('r017-cold.tsv')
assert len(checks) == 7 and sum(int(row[1]) for row in checks) == 269
assert sum(int(row[1]) for row in checks[:5]) == 208
assert all(row[2:] == ['0', '0'] for row in checks)
guard = json.loads((base / 'original-229-guard.json').read_text())
assert guard['archivedRoot'] == [229, 257] and guard['runtimeRoot'] == [78, 257]
assert guard['businessDispatches'] == guard['originalOutcomeQueries'] == 0
statuses = dict(rows('exit-codes.tsv'))
assert statuses.pop('factory-deployed-artifacts-first') == '1'
assert all(status == '0' for status in statuses.values())
print('R192 verified: 34 API2 consumers, 43 wires, 11 factory declarations and 269 cold evidence entries')

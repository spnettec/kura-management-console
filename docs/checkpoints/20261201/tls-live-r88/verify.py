from pathlib import Path
import csv
import hashlib
import json
import re
import subprocess


evidence = Path(__file__).resolve().parent


def read_csv(name):
    with (evidence / name).open(newline='') as stream:
        return list(csv.DictReader(stream))


def fingerprint(name):
    der = subprocess.check_output(
        ['openssl', 'x509', '-in', evidence / name, '-outform', 'DER']
    )
    return hashlib.sha256(der).hexdigest()


phases = ('before', 'staged', 'after', 'cold')
traces = {phase: (evidence / f'{phase}-guest.txt').read_text().splitlines() for phase in phases}
before = traces['before']
assert all(trace[:7] == before[:7] for trace in traces.values())
assert traces['staged'][-1] == before[-1]
assert len({re.search(r'\bino:(\d+)', trace[-1])[1] for trace in traces.values()}) == 3

containers = {
    phase: (evidence / f'{phase}-containers.txt').read_text().splitlines() for phase in phases
}
assert containers['before'] == containers['staged'] == containers['after']
original_center = containers['before'][0].split()
restarted_center = containers['cold'][0].split()
assert original_center[:3] == restarted_center[:3] and original_center[3] != restarted_center[3]
assert containers['before'][1] == containers['cold'][1]
assert (evidence / 'before-center-restart.txt').read_bytes() == (evidence / 'after-center-restart.txt').read_bytes()

observations = {}
for phase in phases:
    row, = read_csv(f'{phase}-pg.csv')
    assert row['id'] == 'r88-gateway' and row['binding_generation'] == '1'
    assert row['certificate_sha256'] == fingerprint('signed.pem')
    assert all(row[key] == 't' for key in ('kura_available', 'online_reported', 'leaf_only'))
    observations[phase] = row
epochs = {phase: row['connection_epoch'] for phase, row in observations.items()}
assert epochs['before'] == epochs['staged'] and len(set(epochs.values())) == 3

tasks = {row['id']: row for row in read_csv('tasks-pg.csv')}
assert len(tasks) == 3
for phase in ('before', 'after', 'cold'):
    sent, done = map(json.loads, (evidence / f'{phase}-task-receipts.jsonl').read_text().splitlines())
    task = tasks[done['id']]
    assert sent['id'] == done['id'] and sent['httpStatus'] == 202
    assert done['state'] == task['state'] == 'SUCCEEDED' and done['op'] == 'agent.status'
    assert task['dispatch_epoch'] == epochs[phase]
    assert task['operation'] == '1' and task['gateway_id'] == 'r88-gateway'

report = json.loads((evidence / 'verified.json').read_text())
old = fingerprint('center-before.pem')
new = fingerprint('center-renewal.pem')
assert old != new
assert report['before'] == [old, old] and report['stagedServesOld']
assert report['after'] == [new, new] and report['newFingerprint'] == new
assert report['caBefore'] == report['caAfter'] and report['state'] == 'APPLIED'
assert report['generationAfter'] == report['operation'] != report['generationBefore']
assert (evidence / 'cold-peers.txt').read_text().splitlines() == [f'28843 {new}', f'28844 {new}']
activation, = (row for row in report['writes'] if row['path'].endswith('/tls-activation'))
assert activation['operationId'] == report['operation']
with (evidence / 'connection-watch.tsv').open() as stream:
    observations = [line.rstrip('\n').split('\t') for line in stream]
first = next(row for row in observations if row[1] == epochs['after'])
delay = int(first[0]) - activation['at']
assert delay >= 0 and first[2:4] == ['t', 't']

print(f'First sample of the new hot epoch: {delay} ms after dispatch.')
print('Three agent.status tasks succeeded on their respective original, hot and cold connection epochs.')
print('Gateway Root, boot, Agent, Main, identity and remote decision agree in all four observations.')

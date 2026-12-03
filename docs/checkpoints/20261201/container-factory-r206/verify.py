"""Read retained evidence only. No gateway writes or container/VM starts."""
from pathlib import Path
import hashlib
import io
import json
import re
import struct

root = Path(__file__).resolve().parent
read = lambda name: (root / name).read_text()
load = lambda name: json.loads(read(name))
pid = read('pid').strip()
business = read('business-id').strip()
factory = 'org.eclipse.kura.container.provider.ContainerInstance'
engine = 'org.eclipse.kura.container.orchestration.provider.ContainerOrchestrationService'
identities = {name: read(name + '-id').strip() for name in ('engine', 'create', 'update', 'delete')}

class Binary:
    def __init__(self, value): self.source = io.BytesIO(value)
    def take(self, count):
        data = self.source.read(count)
        assert len(data) == count
        return data
    def integer(self): return struct.unpack('>i', self.take(4))[0]
    def utf(self): return self.take(struct.unpack('>H', self.take(2))[0]).decode('ascii')
    def names(self):
        count = self.integer()
        assert 0 <= count <= 1024
        values = [self.utf() for _ in range(count)]
        assert len(set(values)) == count
        return set(values)
    def end(self): assert self.source.read() == b''

expected = {'engine': ({}, {engine}, set(), {engine}),
            'create': ({pid: factory}, set(), set(), {pid}),
            'update': ({}, {pid}, set(), {pid}),
            'delete': ({}, set(), {pid}, {pid})}
for role, identity in identities.items():
    data = (root / 'journal' / (identity + '.request')).read_bytes()
    request = Binary(data)
    assert request.integer() == 0x4B4F5031 and request.utf() == 'op-' + identity and request.utf() == 'plan'
    count = request.integer()
    assert 0 <= count <= 512
    created = {request.utf(): request.utf() for _ in range(count)}
    assert (created, request.names(), request.names(), request.names()) == expected[role]
    request.end()
    intent_bytes = (root / 'journal' / (identity + '.intent')).read_bytes()
    intent = Binary(intent_bytes)
    assert intent.integer() == 0x4B434931 and intent.utf() == identity and intent.utf() == 'plan'
    previous = intent.utf()
    assert previous == '' or re.fullmatch('complete-[0-9a-f-]{36}', previous)
    assert intent.names() == expected[role][3]
    intent.end()
    dispatch = Binary((root / 'journal' / (identity + '.dispatch')).read_bytes())
    assert dispatch.integer() == 0x4B4F5031 and dispatch.utf() == 'op-' + identity and dispatch.utf() == 'dispatch'
    assert dispatch.take(32) == hashlib.sha256(data).digest()
    assert dispatch.take(32) == hashlib.sha256(intent_bytes).digest()
    dispatch.end()
    complete = Binary((root / 'journal' / (identity + '.complete')).read_bytes())
    assert complete.integer() == 0x4B434931 and complete.utf() == identity and complete.utf() == 'complete'
    assert complete.take(32) == hashlib.sha256(intent_bytes).digest()
    complete.end()
for suffix in ('request', 'dispatch', 'intent', 'complete'):
    name = identities['engine'] + '.' + suffix
    assert (root / 'engine-journal-before' / name).read_bytes() == (root / 'engine-journal-after' / name).read_bytes() == (root / 'journal' / name).read_bytes()

assert 'engineReceipt=CORE_COMMITTED' in read('configure.log')
assert 'IllegalStateException: Unable to connect to docker cli' in read('configure.log')
assert '400 Bad Request' in read('docker-api132-response.txt')
assert 'Minimum supported API version is 1.44' in read('docker-api132-response.txt')
assert 'actualEngineImagesVerified=true' in read('engine.log')
containers = []
for phase, value in [('create', '20601'), ('cold', '20601'), ('update', '20602')]:
    text = read(phase + '.log')
    assert 'createReceipt=CORE_COMMITTED' in text
    assert 'afterState=ACTIVE' in text and 'businessHealthVerified=true' in text
    assert f'actualHTTP={value} originalBusiness={business}' in text
    assert 'provider=org.eclipse.kura.container.provider location=initial@reference:file:../kura/siblings/container/4s/' in text
    if phase != 'update': assert 'beforeState=4 consumers=[]' in text
    containers.append(re.search(r'actualContainer=([a-f0-9]{64})', text)[1])
assert len(set(containers)) == 3
assert 'updateReceipt=CORE_COMMITTED' in read('update.log')
for phase in ('remove', 'absent'):
    assert 'deleteReceipt=CORE_COMMITTED cmAbsent=true providerAbsent=true actualContainerAbsent=true' in read(phase + '.log')
snapshots = lambda text: set(re.findall(r'^[a-f0-9]{64}  /opt/eclipse/kura/user/snapshots/.*$', text, re.M))
mains = [read('main-' + phase + '.log') for phase in ('create', 'cold', 'absent')]
assert len({re.search(r'MainPID=(\d+)', text)[1] for text in mains}) == 3
assert len({re.search(r'InvocationID=([a-f0-9]+)', text)[1] for text in mains}) == 3
for text in mains:
    assert 'Root 1048610:12956569' in text
    assert '60018f75d2a552fa612a04a584281a61cfd22b491382a6f5d8cc21a77fe086af  /etc/machine-id' in text
    assert 'NoNewPrivs:\t1' in text and 'CapEff:\t0000000000000400' in text
    assert 'Recovery HTTPS 200' in text and 'lease /run/kura-key-service/writers/lease.lock' in text
assert snapshots(mains[0]) == snapshots(mains[1])
assert snapshots(mains[1]) < snapshots(mains[2])
assert snapshots(read('original-config-stopped.txt')) == snapshots(read('upgrade-container.log'))
assert all('Main confirmed fully stopped' in read('restart-' + phase + '.log') for phase in ('cold', 'absent'))

original = load('data-create.json')
for phase, count, last in [('create', 1, '20601'), ('cold', 2, '20601'), ('update', 3, '20602'),
                           ('remove', 3, '20602'), ('absent', 3, '20602'), ('park', 3, '20602')]:
    data = load('data-' + phase + '.json')
    assert data['volume'] == original['volume']
    assert data['files'][0] == original['files'][0]
    assert data['files'][0]['value'] == business + '\n'
    assert [f['inode'] for f in data['files']] == [f['inode'] for f in original['files']]
    assert data['files'][1]['value'] == last + '\n'
    history = data['files'][2]['value'].splitlines()
    assert len(history) == count
    assert history[:min(count, 2)] == [business + ' 20601'] * min(count, 2)
    if count == 3: assert history[-1] == business + ' 20602'
    if phase in ('remove', 'absent', 'park'): assert data['containers'] == ''
for phase, index in [('cold', 1), ('update', 2)]:
    child = load('child-' + phase + '.json')[0]
    assert child['Id'] == containers[index] and child['State']['Running']
    assert child['Image'] == 'sha256:a492b3084b5cc2d14ac499bba80597885457ed35225b9991f28b1d8c37632559'
    host = child['HostConfig']
    assert not host['Privileged'] and host['Memory'] == 33554432
    assert (host['CpuPeriod'], host['CpuQuota']) == (100000, 25000)
    assert host['NetworkMode'] == 'host'
    assert len(child['Mounts']) == 1 and child['Mounts'][0]['Name'] == 'r206-business'

payloads = [line.split('\t') for line in read('installed-payloads.tsv').splitlines() if line.startswith('PAYLOAD\t')]
assert len(payloads) == 267
assert {row[1] for row in payloads} == {'core', 'agent', 'networking', 'gwt', 'deployment', 'wires', 'container'}
assert sorted(x['sha256'] for x in load('dp-payloads.json')) == sorted(row[2] for row in payloads if row[1] == 'container')
artifacts = load('formal-artifacts.json')
assert artifacts[0]['sha256'] == '1dbcc44ee2e5b0d28bfd9388d65dcf534df9ae13ab5c9df61ff8d564ec19eac7'
assert artifacts[0]['source'] == read('container-revision').strip() == 'd4935dc5ac5c6d6f2c5697ea71e424a7df6c1729'
assert 'Debian order 3.0.0~git20261203104213.d4935dc-1 > 3.0.0~git20261202003912.edb013a-1' in read('upgrade-container.log')
assert read('actual-api-selection.log').count('Using Docker API 1.44') == 3
tests = load('full-test-summary.json')
assert sum(t['tests'] for t in tests) == 137
assert all(t['failures'] == t['errors'] == t['skipped'] == 0 for t in tests)
assert len(load('full-test-first-failures.json')[0]['failures']) == 2
comparison = load('cache-api-comparison.json')
assert comparison['installed_sha256'] == '848934f92cae06ba8edeb05cf3cd07599e0ecea47fb9404bb46f4d392eb58f34'
assert comparison['class_difference_count'] == 0

assert read('protected-before.txt') == read('protected-after.txt')
state = load('parked-state.json')
assert state['Status'] == 'exited' and state['Pid'] == 0 and state['ExitCode'] == 130 and not state['OOMKilled']
assert 'poweroff.target' in read('pid1-shutdown.txt') and 'Powering off.' in read('pid1-shutdown.txt')
cold = load('cold-read.json')
assert len(cold) == 19
for row in cold:
    if '/configuration-dispatch-journal-v1/' in row['path']:
        assert (row['mode'], row['uid'], row['gid']) == ('0o600', 993, 990)
        assert row['sha256'] == hashlib.sha256((root / 'journal' / Path(row['path']).name).read_bytes()).hexdigest()
    else:
        data = next(x for x in load('data-park.json')['files'] if x['name'] == Path(row['path']).name)
        assert row['sha256'] == data['sha256']
exits = [line.split('\t') for line in read('exit-codes.tsv').splitlines()]
assert [code for name, code in exits if name == 'build-container-package'] == ['1', '0']
expected_failures = {'alpine-workload-httpd-capability': '1', 'actual-provider-configure': '7', 'stopped-cold-read': '1'}
for name, code in exits:
    if name == 'build-container-package': continue
    assert code == expected_failures.get(name, '0'), (name, code)
assert all([name, code] in exits for name, code in expected_failures.items())
print('R206 original plans, API recovery, first consumer, actual workload, cold data, 267 payloads and protected scenes verified')

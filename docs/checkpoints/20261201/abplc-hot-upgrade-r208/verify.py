"""Read retained evidence only. Does not contact a gateway or run a deployment."""
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import uuid

root = Path(__file__).resolve().parent


def load(name):
    return json.loads((root / name).read_text())


def sha(data):
    return hashlib.sha256(data).digest()


def core_id(client_id):
    digest = bytearray(sha(('YOFC Kura GWT DriverAsset operation v1\0' + client_id).encode())[:16])
    digest[6] = (digest[6] & 15) | 128
    digest[8] = (digest[8] & 63) | 128
    return str(uuid.UUID(bytes=bytes(digest)))


class Receipt(io.BytesIO):
    def integer(self):
        return struct.unpack('>i', self.read(4))[0]

    def utf(self):
        size = struct.unpack('>H', self.read(2))[0]
        return self.read(size).decode('ascii')

    def names(self):
        return {self.utf() for _ in range(self.integer())}


journal = root / 'journal-cold'
for role, pid, factory in [
    ('driver', 'r208-ab-ea25d5854d', 'etherip.driver.ABPlcDriver'),
    ('asset', 'r208-ab-ea25d5854d-asset', 'org.eclipse.kura.wire.WireAsset'),
]:
    calls = load(f'original-browser-create-{role}.json')['requests']
    calls = [c for c in calls if c['method'] == 'createDriverOrAssetConfigurationRecorded']
    assert len(calls) == 1 and calls[0]['status'] == 200 and calls[0]['outcome'] == 'OK'
    identity = core_id(calls[0]['operationIds'][0])
    request_raw = (journal / f'client-operations/{identity}.request').read_bytes()
    intent_raw = (journal / f'{identity}.intent').read_bytes()
    request = Receipt(request_raw)
    assert (request.read(4), request.utf(), request.utf()) == (b'KOP1', 'op-' + identity, 'plan')
    assert (request.integer(), request.utf(), request.utf()) == (1, pid, factory)
    assert (request.names(), request.names(), request.names()) == (set(), set(), {pid})
    assert request.read() == b''
    intent = Receipt(intent_raw)
    assert (intent.read(4), intent.utf(), intent.utf()) == (b'KCI1', identity, 'plan')
    previous = intent.utf()
    assert not previous or re.fullmatch(r'complete-[0-9a-f-]{36}', previous)
    assert intent.names() == {pid} and intent.read() == b''
    dispatch = Receipt((journal / f'client-operations/{identity}.dispatch').read_bytes())
    assert (dispatch.read(4), dispatch.utf(), dispatch.utf()) == (b'KOP1', 'op-' + identity, 'dispatch')
    assert dispatch.read() == sha(request_raw) + sha(intent_raw)
    complete = Receipt((journal / f'{identity}.complete').read_bytes())
    assert (complete.read(4), complete.utf(), complete.utf()) == (b'KCI1', identity, 'complete')
    assert complete.read() == sha(intent_raw)


def file_map(base):
    return {p.relative_to(base): p.read_bytes() for p in base.rglob('*') if p.is_file()}


assert len(file_map(journal)) == 18
assert file_map(journal) == file_map(root / 'journal-before')
inputs = load('cache-before.json')
cached, old, paused = inputs
assert old['sha256'] != paused['sha256'] == cached['sha256']
assert all('Bundle-Version: 0.0.1.SNAPSHOT' in x['manifest'] for x in inputs)
bytecode = (root / 'felix-update-command.javap').read_text()
assert re.search(r'Version\.equals[^\n]*\n\s+323: ifne\s+362[\s\S]*?Bundle\.update:', bytecode)
assert 'ABPlcDriver.readMuti(ABPlcDriver.java:288)' in (root / 'original-pause-provider-errors.log').read_text()
versions = []
owners = []
for phase in ('control', 'successor'):
    artifacts = load(f'artifacts-{phase}.json')
    assert len(artifacts) == (1 if phase == 'control' else 8)
    artifact = next(a for a in artifacts if a['classes'])
    version = artifact['version']
    assert all(a['version'] == version for a in artifacts)
    versions.append(version)
    report = load(f'browser-hot-{phase}.json')
    assert report['pass'] and report['uploadStatus'] == 200
    assert (report['version'], report['verifiedFileSHA256']) == (version, artifact['sha256'])
    live = (root / f'live-{phase}.txt').read_text()
    assert ('main=629\n' in live and 'prepared.enclosingIsAssetDriver=true\n' in live
            and 'prepared.sameClassLoader=true\n' in live)
    assert 'driver.consumer=org.eclipse.kura.wire.component.provider' in live
    owners.append(re.search(r'driver.service.id=(\d+).*? loader=(\d+)', live, re.S).groups())
    for name in ('ABPlcDriver', 'ABPlcDriver$ABPlcPreparedRead'):
        digest = artifact['classes']['etherip/driver/' + name + '.class']
        assert digest == (old if phase == 'control' else paused)['classes']['etherip/driver/' + name + '.class']
        assert any(version in line and digest in line for line in live.splitlines()
                   if line.startswith('class=etherip.driver.' + name + ' '))
    hashes = (root / 'live-package-hashes.txt').read_text()
    assert artifact['sha256'] in hashes
    if phase == 'successor':
        assert artifact['jarSha256'] in hashes
assert versions[0] < versions[1] and owners[0][0] != owners[1][0] and owners[0][1] != owners[1][1]
assert (root / 'main-control.log').read_bytes() == (root / 'main-successor.log').read_bytes()
assert 'Channel operation failed' in load('browser-hot-read-control.json')['errorModal']
assert 'Batch read returned a CIP service error' in (root / 'successor-provider-fallback.log').read_text()
good = load('browser-hot-read-successor.json')
assert good['pass'] and good['actions'] == []
for name, value in [('counter208','20821'), ('enabled208','true'), ('ratio208','208.75')]:
    row = next(row for row in good['rows'] if row['text'].startswith(name))
    assert 'Success' in row['text'] and row['values'] == [value]
assert any('original208READLONGSuccess208000' in row['text'] for row in good['rows'])
assert any('missing208READLONGFailure' in row['text'] for row in good['rows'])
assert (root/'hot-frames-cold.jsonl').read_bytes().startswith((root/'hot-frames.jsonl').read_bytes())
assert load('tests-successor.json')['totals'] == dict(tests=52, skipped=6, errors=0, failures=0)
assert (root/'protected-before.txt').read_bytes() == (root/'protected-after.txt').read_bytes()
state = load('parked-state.json')
assert (state['Status'],state['Pid'],state['OOMKilled']) == ('exited',0,False)
assert 'Powering off.' in (root/'pid1-shutdown.txt').read_text()
print('R208: both original receipts, hot upgrade and loaded classes, original values and 18 records verified')

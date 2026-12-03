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
driver = (root / 'pid').read_text().strip()
for phase, pid, factory, method in [
    ('create-driver-retry1', driver, 'etherip.driver.ABPlcDriver', 'create'),
    ('create-asset', driver+'-asset', 'org.eclipse.kura.wire.WireAsset', 'create'),
    ('delete-asset', driver+'-asset', None, 'delete'),
    ('delete-driver', driver, None, 'delete'),
]:
    calls = [x for x in load(f'browser-{phase}.json')['requests'] if x['method'].lower().startswith(method)]
    assert len(calls) == 1 and calls[0]['status'] == 200 and calls[0]['outcome'] == 'OK'
    ident = core_id(calls[0]['operationIds'][0])
    raw = (journal / f'client-operations/{ident}.request').read_bytes()
    intent_raw = (journal / f'{ident}.intent').read_bytes()
    request = Receipt(raw)
    assert (request.read(4), request.utf(), request.utf()) == (b'KOP1', 'op-'+ident, 'plan')
    expected = {pid: factory} if factory else {}
    assert {request.utf():request.utf() for _ in range(request.integer())} == expected
    assert (request.names(), request.names(), request.names()) == (set(), set() if factory else {pid}, {pid})
    assert request.read() == b''
    intent = Receipt(intent_raw)
    assert (intent.read(4), intent.utf(), intent.utf()) == (b'KCI1', ident, 'plan')
    previous = intent.utf()
    assert not previous or re.fullmatch(r'complete-[0-9a-f-]{36}', previous)
    assert intent.names() == {pid} and intent.read() == b''
    dispatch = Receipt((journal / f'client-operations/{ident}.dispatch').read_bytes())
    assert (dispatch.read(4), dispatch.utf(), dispatch.utf()) == (b'KOP1', 'op-'+ident, 'dispatch')
    assert dispatch.read() == sha(raw) + sha(intent_raw)
    complete = Receipt((journal / f'{ident}.complete').read_bytes())
    assert (complete.read(4), complete.utf(), complete.utf()) == (b'KCI1', ident, 'complete')
    assert complete.read() == sha(intent_raw)


def files(name):
    directory = root / name
    return {p.relative_to(directory):p.read_bytes() for p in directory.rglob('*') if p.is_file()}


baseline = files('journal-baseline')
assert len(baseline) == 12 and baseline == files('journal-retained')
final = files('journal-cold')
assert len(final) == 20 and final == files('journal-deleted-cold')
assert all(final[path] == data for path, data in baseline.items())

phases = ['baseline','removed','cold-absent','reinstalled','deleted','deleted-cold']
snapshots = []
pids = []
pin = load('dp-input.json')
for phase in phases:
    state = (root / f'state-{phase}.txt').read_text()
    assert 'Root=1048610:12986741' in state
    pids.append(re.search(r'MainPID=(\d+)',state)[1])
    snapshots.append([line for line in state.splitlines() if '/snapshots/' in line])
    if phase in ('removed','cold-absent'):
        assert 'yofc-iot-apps-abplc_' not in state
    else:
        assert pin['sha256'] in state
    app = (root / f'observe-{phase}.log').read_text()
    assert f'logicalPid={driver}' in app
    assert 'targetServiceObjectAcquired=false' in app
    assert ('cmCount=0' if phase.startswith('deleted') else 'cmCount=1') in app
    assert ('assetCmCount=0' if phase.startswith('deleted') else 'assetCmCount=1') in app
    assert ('targetReferenceCount=1' if phase in ('baseline','reinstalled') else 'targetReferenceCount=0') in app

assert pids[0] == pids[1] and pids[2] == pids[3] == pids[4] and len(set(pids)) == 3
assert all(snap == snapshots[0] for snap in snapshots[:4])
assert snapshots[4] == snapshots[5] and len(snapshots[4]) == len(snapshots[0]) + 2
assert pin['jarSha256'] in (root / 'reinstalled-bundle-sha.txt').read_text()
assert load('browser-uninstall-dp.json')['dispatchStatus'] == 200
assert load('browser-reinstall-dp.json')['sha256'] == pin['sha256']
for name in ('baseline-read','reinstalled-read'):
    rows = load(f'browser-{name}.json')['rows']
    for channel, value in [('counter209','20901'),('ratio209','209.25'),('enabled209','true')]:
        row = next(r for r in rows if r['text'].startswith(channel))
        assert 'Success' in row['text'] and row['values'] == [value]
    assert any('original209READLONGSuccess209000' in r['text'] for r in rows)
guard = load('browser-guard-driver-delete.json')
assert 'cannot be removed' in guard['confirmation'] and guard['actions'] == []
assert not any(x['method'].startswith('delete') for x in guard['requests'])
assert '[[209000], [20901], [209.25], [True]]' in (root / 'peer-final.log').read_text()
assert (root/'frames-parked.jsonl').read_bytes().startswith((root/'frames-final.jsonl').read_bytes())
assert (root/'protected-before').read_bytes() == (root/'protected-after.txt').read_bytes()
assert 'Powering off.' in (root/'pid1-shutdown.txt').read_text()
state=load('parked-state.json')
assert (state['Status'],state['Pid'],state['OOMKilled']) == ('exited',0,False)
assert sum(l.startswith('PAYLOAD\t') for l in (root/'installed-base-payloads.tsv').read_text().splitlines()) == 265
print('R209: original settings retained across absent cold boot, exact DP restored, explicit deletion and no revival verified')

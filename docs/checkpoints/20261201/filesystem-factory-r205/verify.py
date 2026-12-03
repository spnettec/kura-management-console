"""Read retained R205 evidence; never contact or mutate an original scene."""
from pathlib import Path
import hashlib
import io
import json
import re
import struct
import subprocess

root = Path(__file__).resolve().parent
read = lambda name: (root / name).read_text()
create = read('create-id').strip()
delete = read('delete-id').strip()
pid = read('pid').strip()
factory = 'org.eclipse.kura.core.keystore.FilesystemKeystoreServiceImpl'
store = '26a468087fdd56d0b2090062e184226bc92af0404d921e8dff938756a786ea30'
certificate = 'c9f0c681b92afeaf409d9c10cab05491115df6c51c1d286d591818e328ed10f5'
inode = '(dev=100022,ino=12955458)'
phases = ['create', 'cold', 'remove', 'absent']

class Binary:
    def __init__(self, data):
        self.source = io.BytesIO(data)

    def take(self, size):
        data = self.source.read(size)
        assert len(data) == size
        return data

    def integer(self):
        return struct.unpack('>i', self.take(4))[0]

    def utf(self):
        # Original IDs, factory and PID names in this receipt are all ASCII.
        return self.take(struct.unpack('>H', self.take(2))[0]).decode('ascii')

    def names(self):
        count = self.integer()
        assert 0 <= count <= 1024
        result = [self.utf() for _ in range(count)]
        assert len(set(result)) == count
        return set(result)

    def end(self):
        assert self.source.read() == b''


for identity, expected_created, expected_deleted in [(create, {pid: factory}, set()), (delete, {}, {pid})]:
    request = (root / 'journal' / (identity + '.request')).read_bytes()
    data = Binary(request)
    assert data.integer() == 0x4B4F5031 and data.utf() == 'op-' + identity and data.utf() == 'plan'
    count = data.integer()
    assert 0 <= count <= 512
    created = {data.utf(): data.utf() for _ in range(count)}
    assert created == expected_created
    assert data.names() == set()  # update set
    assert data.names() == expected_deleted
    assert data.names() == {pid}
    data.end()
    intent = (root / 'journal' / (identity + '.intent')).read_bytes()
    data = Binary(intent)
    assert data.integer() == 0x4B434931 and data.utf() == identity and data.utf() == 'plan'
    previous = data.utf()
    assert previous == '' or re.fullmatch('complete-[a-f0-9-]{36}', previous)
    assert data.names() == {pid}
    data.end()
    dispatch = Binary((root / 'journal' / (identity + '.dispatch')).read_bytes())
    assert dispatch.integer() == 0x4B4F5031 and dispatch.utf() == 'op-' + identity and dispatch.utf() == 'dispatch'
    assert dispatch.take(32) == hashlib.sha256(request).digest()
    assert dispatch.take(32) == hashlib.sha256(intent).digest()
    dispatch.end()
    completion = Binary((root / 'journal' / (identity + '.complete')).read_bytes())
    assert completion.integer() == 0x4B434931 and completion.utf() == identity and completion.utf() == 'complete'
    assert completion.take(32) == hashlib.sha256(intent).digest()
    completion.end()

for phase in phases:
    log = read(phase + '.log')
    assert f'phase={phase} MainPID=' in log
    assert f'create=op-{create} delete=op-{delete} logicalPid={pid}' in log
    assert f'certificateSha256={certificate} storeSha256={store} storeFileKey={inode}' in log
    assert 'privateKeySignatureVerified=true' in log
    if phase in ('create', 'cold'):
        assert 'createReceipt=CORE_COMMITTED afterState=ACTIVE' in log
        assert 'businessReadWriteVerified=true' in log and 'snapshotClearPasswordAbsent=true' in log
        assert 'beforeState=8 consumers=' in log  # already ACTIVE before the test consumer
        assert 'org.eclipse.kura.core.keystore-2.0.0-SNAPSHOT.jar' in log
    else:
        assert 'delete=CORE_COMMITTED cmAbsent=true providerAbsent=true' in log

mains = [read('main-' + phase + '.log') for phase in ('create', 'cold', 'absent')]
assert len(set(re.search(r'MainPID=(\d+)', log)[1] for log in mains)) == 3
assert len(set(re.search(r'InvocationID=([a-f0-9]+)', log)[1] for log in mains)) == 3
for log in mains:
    assert 'Root 1048610:12953207' in log
    assert '779a54a32bc9c6fc3a4066063a0e3e02341fec74c19df941a261845a87cbab62  /etc/machine-id' in log
    assert 'NoNewPrivs:\t1' in log and 'CapEff:\t0000000000000400' in log
    assert 'Recovery HTTPS 200' in log and 'lease /run/kura-key-service/writers/lease.lock' in log
snapshots = lambda log: set(re.findall(r'^[a-f0-9]{64}  /opt/eclipse/kura/user/snapshots/.*$', log, re.M))
assert snapshots(mains[0]) == snapshots(mains[1])
assert snapshots(mains[1]) < snapshots(mains[2])
assert all('Main confirmed fully stopped' in read('restart-' + phase + '.log') for phase in ('cold', 'absent'))
assert read('protected-before.txt') == read('protected-after.txt')
assert read('outer-parked.tsv').split()[1:] == ['exited', '0', '0', 'false', '[]']
assert 'passwd\tkurad\t993\t990' in read('guest-accounts.tsv')
cold = json.loads(read('cold-read.json'))
assert len(cold) == 9
for item in cold:
    assert (item['mode'], item['uid'], item['gid']) == ('0600', 993, 990)
    if item['path'].endswith('/store.p12'):
        assert item['sha256'] == store
    else:
        assert item['sha256'] == hashlib.sha256((root / 'journal' / Path(item['path']).name).read_bytes()).hexdigest()
payloads = [line.split('\t') for line in read('installed-payloads.tsv').splitlines() if line.startswith('PAYLOAD\t')]
assert len(payloads) == 265
assert {row[1] for row in payloads} == {'core', 'networking', 'gwt', 'deployment', 'wires', 'agent'}
for name in ('create', 'cold'):
    subprocess.run(['openssl', 'req', '-in', str(root / 'public' / (name + '.csr')), '-verify', '-noout'], check=True)
    assert (root / 'public' / (name + '.csr-pubkey.pem')).read_bytes() == (root / 'public' / (name + '.cert-pubkey.pem')).read_bytes()
exits = dict(line.split('\t') for line in read('exit-codes.tsv').splitlines())
failures = {'initial-probe-classpath-shell-variable': '127', 'probe-compile-from-installed-api': '1', 'stopped-cold-read': '1', 'initial-checksum-generator-python39': '1', 'raw-evidence-whitespace-check': '2'}
assert all(exits.get(name) == code for name, code in failures.items())
assert all(code == '0' for name, code in exits.items() if name not in failures)
for name in phases:
    assert exits['actual-provider-' + name] == '0'
assert exits['stopped-cold-read-correct-gid'] == '0'
assert len(read('source-lineage.tsv').splitlines()) == 6
assert len(read('installed-versions.tsv').splitlines()) == 6
assert all(line.endswith('\tancestor\tclean') for line in read('source-lineage.tsv').splitlines())
assert all(line.endswith('\theyoulin-kura') for line in read('branches.tsv').splitlines())
package = json.loads(read('agent-package.json'))
assert package['runtimeProfile'] == 'native-nonroot-v1'
assert package['sha256'] == 'f7470fcf9c7ba922199786fc3e97b77da4ec502dfae980035ca355fd1d15b5c8'
assert any(row[1:3] == ['agent', package['binarySha256']] and row[3].endswith('/yofc-management-agent') for row in payloads)
assert hashlib.sha256((root / 'probe.jar').read_bytes()).hexdigest() == '972c12bf763a68e1a7a1c2ddb74d943a2e6862f6409a3a8b1ec57115e02e73e9'
print('R205 original create/delete journals, actual provider use, same-Root cold reads, 265 payloads and protected scenes verified')

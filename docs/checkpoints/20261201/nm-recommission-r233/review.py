"""Review a new source after completed handback using the installed root-only broker."""
import hashlib
import json
import subprocess
import uuid
from pathlib import Path

BASE = Path('/srv/yofc-r229')
WRITER = Path('/var/lib/kura-management-nm-writer')
assert Path.cwd() == BASE / 'r233'
assert (BASE / 'root').read_text().strip() == subprocess.check_output(['stat', '-c', '%d:%i', '/'], text=True).strip()
assert (BASE / 'boot.id').read_bytes() == Path('/proc/sys/kernel/random/boot_id').read_bytes()
source = (BASE / 'commissioning-probe.py').read_text().split('from time import sleep')[0]
exec(compile(source, 'commissioning socket', 'exec'))
parent = (BASE / 'operation.id').read_text().strip()
method = 'network.nm.writer.handover'


def snapshot():
    files = {}
    for path in sorted(WRITER.rglob('*')):
        assert not path.is_symlink()
        meta = path.stat()
        if path.is_file():
            with path.open('rb') as stream:
                digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        else:
            assert path.is_dir()
            digest = None
        files[str(path.relative_to(WRITER))] = (meta.st_dev, meta.st_ino, meta.st_mode, meta.st_uid, meta.st_gid, digest)
    return files


def kernel():
    return json.loads(subprocess.check_output(['nft', '-j', '-s', '-a', '-p', 'list', 'ruleset']))


def checkpoints():
    return subprocess.check_output(['busctl', '--system', 'get-property', 'org.freedesktop.NetworkManager',
                                    '/org/freedesktop/NetworkManager', 'org.freedesktop.NetworkManager', 'Checkpoints'])


before, rules = snapshot(), kernel()
assert checkpoints() == b'ao 0\n'
assert call('agent.status')['result']['kuraAvailable'] is True
response = call(method, {'action': 'review'})
print('Formal ordinary source review', json.dumps(response, sort_keys=True), flush=True)
review = response['result']
assert review['state'] == 'HANDBACK_RELEASED' and review['operationId'] == parent
assert review['releaseReceiptSha256'] == '6ff965abc550598146c52ee8319fed2a5f8eefae3f219744bd5d1083c490493e'
assert review['preparationReady'] is False and review['ownerGrant'] is False and review['kernelEffect'] is False
candidate = review['recommissionSource']
assert int(candidate['kernelGeneration']) > 0 and len(candidate['sourceDigest']) == 64
assert candidate['nativeSource']['selectedRuleCount'] > 0
assert candidate['nativeSource']['sourceDigest'] == candidate['sourceDigest']
with Path('review.json').open('x') as output:
    json.dump(review, output, indent=2, sort_keys=True)

# A draft identifier cannot open the previous Root's write fence.
new_id = str(uuid.uuid4())
refused = call(method, {'action': 'prepare', 'operationId': new_id, 'sourceDigest': candidate['sourceDigest']})
assert refused == {'error': 'FORBIDDEN'}, refused
print('Fresh prepare refused before dispatch', new_id, refused, flush=True)
original = call(method, {'action': 'original', 'operationId': parent})
assert original['result']['state'] == 'COMMITTED' and original['result']['operationId'] == parent
print('Historical original still readable', parent, original['result']['state'], flush=True)
assert checkpoints() == b'ao 0\n'
assert before == snapshot() and rules == kernel()
print('Unchanged original writer paths including directories', len(before), flush=True)

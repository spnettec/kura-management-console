import hashlib
import json
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parent.parent
evidence = root / 'evidence'
container = (evidence / 'id').read_text().strip()
docker = ['docker','--context','orbstack']
metadata = subprocess.check_output([*docker,'inspect','-f','{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}',container],text=True).strip()
assert metadata == 'r204-docker-stop-review []'
archive = root / 'artifacts/docker-engine-bins.tar'
with archive.open('rb') as handle:
    expected = hashlib.file_digest(handle,'sha256').hexdigest()
guest_path = '/srv/yofc-r204/docker-engine-bins.tar'
actual = subprocess.check_output([*docker,'exec',container,'sha256sum',guest_path],text=True).split()[0]
assert actual == expected

def host_available_kib():
    return int(subprocess.check_output(['df','-Pk',str(root)],text=True).splitlines()[-1].split()[3])

before = host_available_kib()
program = r'''
import hashlib
import json
from pathlib import Path
import sys
archive = Path('/srv/yofc-r204/docker-engine-bins.tar')
assert archive.is_file() and not archive.is_symlink()
with archive.open('rb') as handle:
    assert hashlib.file_digest(handle,'sha256').hexdigest() == sys.argv[1]
for process in Path('/proc').iterdir():
    if not process.name.isdigit():
        continue
    try:
        descriptors = list((process / 'fd').iterdir())
    except (FileNotFoundError, ProcessLookupError):
        continue
    for descriptor in descriptors:
        try:
            destination = descriptor.readlink()
        except (FileNotFoundError, ProcessLookupError):
            continue
        assert destination != archive, (process.name, str(descriptor))
before = archive.stat()
result = {'path':str(archive),'sha256':sys.argv[1],'bytes':before.st_size,'allocatedKiB':before.st_blocks // 2}
archive.unlink()
assert not archive.exists()
print(json.dumps(result))
'''
result = json.loads(subprocess.check_output(
    [*docker,'exec','-i',container,'python3','-B','-',expected],input=program,text=True))
result['hostBeforeKiB'] = before
result['hostAfterKiB'] = host_available_kib()
result['hostFreeDeltaKiB'] = result['hostAfterKiB'] - result['hostBeforeKiB']
result['workspaceDirectoryReductionKiB'] = 0
result['retainedSource'] = str(archive)
(evidence / 'cleanup.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))

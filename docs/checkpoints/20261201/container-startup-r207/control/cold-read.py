from pathlib import Path
import hashlib
import json
import subprocess
import tarfile

root = Path(__file__).resolve().parents[1]
identity = (root / 'evidence/id').read_text().strip()
docker = ['docker', '--context', 'orbstack']
state = json.loads(subprocess.check_output(docker + ['inspect', identity]))[0]
assert state['State']['Status'] == 'exited' and state['State']['Pid'] == 0
assert state['State']['ExitCode'] == 130 and not state['State']['OOMKilled']
assert state['Config']['Labels']['org.yofc.kura.fixture'] == 'r207-container-startup'
assert not state['Mounts']
rows = []
paths = [(f'/opt/eclipse/kura/data/configuration-dispatch-journal-v1/{entry.name}'
          if entry.suffix in ('.intent', '.complete')
          else f'/opt/eclipse/kura/data/configuration-dispatch-journal-v1/client-operations/{entry.name}', entry, 0o600, 993, 990)
         for entry in sorted((root / 'evidence/journal').rglob('*')) if entry.suffix in ('.request','.dispatch','.intent','.complete')]
files = json.loads((root / 'evidence/data-park.json').read_text())['files']
for file in files:
    paths.append(('/var/lib/yofc-r207-docker/volumes/r207-business/_data/' + file['name'], None,
                  int(file['mode'], 8), file['uid'], file['gid']))
for source, retained, mode, uid, gid in paths:
    with subprocess.Popen(docker + ['cp', f'{identity}:{source}', '-'], stdout=subprocess.PIPE) as process:
        with tarfile.open(fileobj=process.stdout, mode='r|') as archive:
            entries = 0
            for member in archive:
                entries += 1
                assert member.isfile() and (member.mode, member.uid, member.gid) == (mode, uid, gid)
                data = archive.extractfile(member).read()
                digest = hashlib.sha256(data).hexdigest()
                if retained:
                    assert retained.read_bytes() == data
                else:
                    original = next(file for file in files if source.endswith('/' + file['name']))
                    assert original['sha256'] == digest and original['value'].encode() == data
                rows.append(dict(path=source, sha256=digest, bytes=len(data), mode=oct(mode), uid=uid, gid=gid))
            assert entries == 1
        assert process.wait() == 0
print(json.dumps(rows, indent=2))

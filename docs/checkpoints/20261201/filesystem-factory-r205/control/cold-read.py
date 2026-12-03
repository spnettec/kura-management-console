from pathlib import Path
import hashlib
import json
import subprocess
import tarfile

root = Path(__file__).resolve().parents[1]
identity = (root / 'evidence/id').read_text().strip()
state = json.loads(subprocess.check_output(['docker', '--context', 'orbstack', 'inspect', identity]))[0]
assert state['State']['Status'] == 'exited' and state['State']['Pid'] == 0
assert state['State']['ExitCode'] == 0 and not state['State']['OOMKilled']
assert state['Config']['Labels']['org.yofc.kura.fixture'] == 'r205-filesystem-factory'
assert not state['Mounts']
rows = []
paths = [(f'/opt/eclipse/kura/data/configuration-dispatch-journal-v1/{entry.name}'
          if entry.suffix in ('.intent', '.complete')
          else f'/opt/eclipse/kura/data/configuration-dispatch-journal-v1/client-operations/{entry.name}', entry)
         for entry in sorted((root / 'evidence/journal').iterdir())]
paths.append(('/opt/eclipse/kura/data/r205-factory/store.p12', None))
for source, retained in paths:
    with subprocess.Popen(['docker', '--context', 'orbstack', 'cp', f'{identity}:{source}', '-'],
                          stdout=subprocess.PIPE) as process:
        with tarfile.open(fileobj=process.stdout, mode='r|') as archive:
            entries = 0
            for member in archive:
                entries += 1
                assert member.isfile() and member.mode == 0o600 and member.uid == 993 and member.gid == 990
                data = archive.extractfile(member).read()
                digest = hashlib.sha256(data).hexdigest()
                if retained:
                    assert retained.read_bytes() == data
                else:
                    assert digest == '26a468087fdd56d0b2090062e184226bc92af0404d921e8dff938756a786ea30'
                rows.append(dict(path=source, sha256=digest, bytes=len(data), mode='0600', uid=member.uid, gid=member.gid))
            assert entries == 1
        assert process.wait() == 0
print(json.dumps(rows, indent=2))

"""Stream the pinned packages into the R296 guest over orbctl run stdin, verifying each SHA-256 inside the guest."""
import hashlib, subprocess, sys
from pathlib import Path
scene = Path(__file__).resolve().parents[1]; base = scene.parent
identity = (scene/'evidence/id').read_text().strip()
for line in (scene/'control/input-pins.tsv').read_text().splitlines():
    role, digest, revision, rel = line.split('\t')
    if role in ('deps-ssh',): continue
    src = base/rel
    with src.open('rb') as stream:
        assert hashlib.file_digest(stream, 'sha256').hexdigest() == digest, src
        stream.seek(0)
        subprocess.run(['orbctl','run','-m',identity,'-u','root','sh','-ec',
                        'cd /srv/yofc-r296; umask 077; mkdir -p packages; set -C; cat > "packages/$2.deb"; printf "%s  packages/$2.deb\n" "$1" | sha256sum --status -c -; ln -sfn "packages/$2.deb" "$3.deb"; echo "$3 $2"',
                        'sh', digest, role, role], stdin=stream, check=True)
    print(role, digest[:12], rel, flush=True)

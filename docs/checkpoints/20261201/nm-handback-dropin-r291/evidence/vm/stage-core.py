"""Stream the R291 Core deb into the R290 gateway over orbctl run stdin, verifying its SHA-256 inside the guest."""
import hashlib, subprocess
from pathlib import Path
base = Path(__file__).resolve().parent.parent
identity = (base.parent/'nm-cross-boot-r290/evidence/id').read_text().strip()
digest, name = (base/'evidence/core-sha256.txt').read_text().split()
src = base/'artifacts'/name
with src.open('rb') as stream:
    assert hashlib.file_digest(stream, 'sha256').hexdigest() == digest
    stream.seek(0)
    subprocess.run(['orbctl','run','-m',identity,'-u','root','sh','-ec',
                    'cd /srv/yofc-r289; umask 077; set -C; cat > core-r291.deb; printf "%s  core-r291.deb\n" "$1" | sha256sum --status -c -; sha256sum core-r291.deb; dpkg-deb -f core-r291.deb Package Version Architecture',
                    'sh', digest], stdin=stream, check=True)
print('staged', name, digest)

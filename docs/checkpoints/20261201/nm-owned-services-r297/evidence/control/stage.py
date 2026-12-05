"""Stream the nine pinned packages (R236 pins) into the VM over orbctl run stdin, verifying each SHA-256 inside."""
import hashlib, subprocess, sys
from pathlib import Path
base = Path(sys.argv[1]); identity = (base/'evidence/id').read_text().strip()
target = '/srv/yofc-r297'
for line in (base/'control/input-pins.tsv').read_text().splitlines():
    role, digest, commit, path = line.split('\t')
    if role == 'deps-nft':
        continue  # nftables comes from apt in the VM
    src = Path(path) if path.startswith("/") else base.parents[1]/path
    with src.open('rb') as stream:
        assert hashlib.file_digest(stream, 'sha256').hexdigest() == digest, src
        stream.seek(0)
        subprocess.run(['orbctl','run','-m',identity,'-u','root','sh','-ec',
                        'cd "$1"; umask 077; mkdir -p packages; set -C; cat > "packages/$2.deb"; printf "%s  packages/$2.deb\n" "$2" | sha256sum --status -c -; ln -sf "packages/$2.deb" "$3.deb"; echo "$3 $2"',
                        'sh', target, digest, role], stdin=stream, check=True)
    print(role, digest[:12], path, flush=True)

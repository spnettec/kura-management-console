from pathlib import Path
import hashlib
import subprocess

scene = Path(__file__).resolve().parents[1]
parent = scene.parent
identity = (scene/'evidence/id').read_text().strip()
rows = (scene/'control/input-pins.tsv').read_text().splitlines()
for row in rows:
    role, digest, revision, source = row.split('\t')
    src = parent/source
    target = '/srv/yofc-r356e'
    with src.open('rb') as stream:
        assert hashlib.file_digest(stream, 'sha256').hexdigest() == digest, src
        stream.seek(0)
        subprocess.run(['docker', '--context', 'orbstack', 'exec', '-i', identity, 'sh', '-ec',
                        'cd "$1"; umask 077; mkdir -p packages; set -C; '
                        'if test -L "$4"; then test "$(readlink "$4")" = "$2"; '
                        'printf "%s  %s\n" "$3" "$2" | sha256sum --status -c -; exit; fi; cat > "$2"; '
                        'printf "%s  %s\\n" "$3" "$2" | sha256sum --status -c -; ln -s "$2" "$4"',
                        'sh', target, 'packages/'+digest+'.deb', digest, role+'.deb'], stdin=stream, check=True)
    print(row, flush=True)

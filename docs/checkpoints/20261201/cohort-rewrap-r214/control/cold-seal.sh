#!/bin/bash
set -euo pipefail
b=$(cd "$(dirname "$0")/.." && pwd)
id=$(cat "$b/evidence/id")
d=(docker --context orbstack)
r=("$b/control/record.sh")
test "$("${d[@]}" inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{.State.Status}} {{json .Mounts}}' "$id")" = 'r214-cohort-rewrap running []'
bash "${r[@]}" final-originals-after-format-switch "${d[@]}" exec -i "$id" python3 -I -B - < "$b/control/cold-manifest.py"
bash "${r[@]}" park "${d[@]}" exec "$id" systemctl poweroff --no-block
for i in {1..50}; do
    test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" != exited || break
    sleep 1
done
test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.Pid}} {{.State.OOMKilled}}' "$id")" = 'exited 0 false'
"${d[@]}" inspect -f '{{.Id}} {{.State.Status}} {{.State.Pid}} {{.State.OOMKilled}} {{.State.ExitCode}}' "$id" > "$b/evidence/parked-state.log"
"${d[@]}" logs --tail 25 "$id" 2>&1 | grep -F 'Powering off.' > "$b/evidence/poweroff.log"
python3.12 - "$b" <<'PY' > "$b/evidence/cold-originals.log"
from pathlib import Path
import hashlib, subprocess, sys
r=Path(sys.argv[1])
id=(r/'evidence/id').read_text().strip()
d=['docker','--context','orbstack']
assert subprocess.check_output(d+['inspect','-f','{{.State.Status}} {{.State.Pid}} {{.State.OOMKilled}}',id],text=True).strip()=='exited 0 false'
tmp=r/'private/cold'
tmp.mkdir(mode=0o700)
targets=tmp/'originals.sha256'
subprocess.run(d+['cp',id+':/srv/yofc-r214/originals-cold.sha256',str(targets)],check=True)
for line in targets.read_text().splitlines():
    digest, path=line.split('  ',1)
    scratch=tmp/'one'
    subprocess.run(d+['cp',id+':'+path,str(scratch)],check=True)
    with scratch.open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==digest,path
    print(line)
    scratch.unlink()
PY
test "$(wc -l < "$b/evidence/cold-originals.log" | tr -d ' ')" = 24
printf 'cold-originals\t0\n' >> "$b/evidence/exit-codes.tsv"
{
    "${d[@]}" inspect -f '{{.Id}} {{.State.Status}} {{.State.Pid}} {{.State.StartedAt}}' 55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead
    "${d[@]}" exec 55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead stat -c 'Root %d:%i' /
    orb -m yofc-publication-r21-20261201 -u root sh -ec 'stat -c "Root %d:%i" /; cat /proc/sys/kernel/random/boot_id'
} > "$b/evidence/protected-after"
cmp "$b/evidence/protected-before" "$b/evidence/protected-after"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort | diff - <(sort "$b/evidence/before-docker")
orbctl list --running | diff - "$b/evidence/before-orb"
prlctl list -o uuid --no-header | diff - "$b/evidence/before-parallels"
printf 'preservation\t0\n' >> "$b/evidence/exit-codes.tsv"

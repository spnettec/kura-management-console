#!/bin/bash
# Formal Networking + firewall-only packages from the registered commit in a detached worktree (R275 recipe).
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
git -C "$r/../../kura-networking" worktree prune
git -C "$r/../../kura-networking" worktree add --detach "$r/source" HEAD > "$r/evidence/build-worktree.log" 2>&1
test -z "$(git -C "$r/source" status --porcelain)"
git -C "$r/source" log -1 --format='networking %H' > "$r/evidence/lineage"
qualifier=$(date -u '+%Y%m%d%H%M%S'); printf '%s\n' "$qualifier" > "$r/evidence/build-qualifier"
cd "$r/source"
cmd=(bash "$r/control/maven.sh" "-Dkura.build.qualifier=$qualifier" -Dpackage.revision=297 -pl distrib,distrib-firewall -am package)
printf '%q ' "${cmd[@]}" > "$r/evidence/build.command"; printf '\n' >> "$r/evidence/build.command"
"$r/control/record.sh" build-networking "${cmd[@]}"
shopt -s nullglob
full=("$r"/source/distrib/target/deb/kura-networking-*_all.deb); fw=("$r"/source/distrib-firewall/target/deb/kura-firewall-only-*_all.deb)
test "${#full[@]}" = 1 && test "${#fw[@]}" = 1
mkdir -p "$r/artifacts"; cp -p "${full[0]}" "$r/artifacts/networking-r297.deb"; cp -p "${fw[0]}" "$r/artifacts/firewall-only-r297.deb"
(cd "$r/artifacts" && shasum -a 256 networking-r297.deb firewall-only-r297.deb > "$r/evidence/deb-sha256s.txt"); cat "$r/evidence/deb-sha256s.txt"
python3 - "$r/source" <<'PY' > "$r/evidence/formal-tests-summary.tsv"
from pathlib import Path
import sys, xml.etree.ElementTree as xml
from collections import defaultdict
counts=defaultdict(lambda:[0,0,0,0]); attrs=('tests','failures','errors','skipped')
for f in sorted(Path(sys.argv[1]).glob('**/surefire-reports/TEST-*.xml')):
    suite=xml.parse(f).getroot(); module=f.parts[-4]
    for i,k in enumerate(attrs): counts[module][i]+=int(suite.attrib[k])
for name,row in sorted(counts.items()): print(name,*row,sep='\t')
total=[sum(row[i] for row in counts.values()) for i in range(4)]
assert total[0]>2000 and total[1]==total[2]==0,total
print('TOTAL',*total,sep='\t')
PY
tail -1 "$r/evidence/formal-tests-summary.tsv"

#!/bin/bash
# R386: the Networking package from the branch head (3b40be2): a refused boot restore leaves the gateway open and records
# why (user decision of 2026-12-08); the R297 recipe and cache chain, the formal build with its tests, revision 386.
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); b=$(dirname "$r"); workspace=$(dirname "$b"); e="$r/evidence"
export JAVA_HOME=$(/usr/libexec/java_home -v 21)
export PATH="$JAVA_HOME/bin:$PATH"
rev=3b40be29216f284e3d10f9bc8361305f4b711a97
git -C "$workspace/kura-networking" worktree prune
git -C "$workspace/kura-networking" worktree add --detach "$r/networking-source" "$rev" > "$e/networking-worktree.log" 2>&1
test "$(git -C "$r/networking-source" rev-parse HEAD)" = "$rev"
qualifier=$(date -u '+%Y%m%d%H%M%S'); printf '%s\n' "$qualifier" > "$e/networking-qualifier"
cd "$r/networking-source"
"$r/control/record.sh" build-networking bash "$r/control/maven-networking.sh" "-Dkura.build.qualifier=$qualifier" -Dpackage.revision=386 -pl distrib,distrib-firewall -am package
shopt -s nullglob
deb=("$r"/networking-source/distrib/target/deb/kura-networking-*_all.deb); fw=("$r"/networking-source/distrib-firewall/target/deb/kura-firewall-only-*_all.deb)
test "${#deb[@]}" = 1 && test "${#fw[@]}" = 1
mkdir -p "$r/artifacts"; cp -p "${deb[0]}" "$r/artifacts/networking-r386.deb"; cp -p "${fw[0]}" "$r/artifacts/firewall-only-r386.deb"
(cd "$r/artifacts" && shasum -a 256 networking-r386.deb firewall-only-r386.deb > "$e/deb-sha256s.txt"); cat "$e/deb-sha256s.txt"
python3 - "$r/networking-source" <<'PY' > "$e/formal-tests-summary.tsv"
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
tail -1 "$e/formal-tests-summary.tsv"
echo "=== networking r386 built: $(cat "$e/deb-sha256s.txt" | head -1)"

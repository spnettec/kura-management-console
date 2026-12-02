#!/bin/bash
set -euo pipefail
cd /srv/yofc-r138
test "$(stat -c %d:%i /)" = 191:11705118
copy=/opt/eclipse/.kura-preserve
intent="$copy/.framework-handoff.json"
orig=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["maintenanceId"])' "$intent")
test "$orig" = f8a96577-a5e9-482c-8f2e-7c32dde237d2
test "$(sha256sum "$intent" | cut -d' ' -f1)" = 3bc4fd4cafd1c2c0e4005554e2cdb061e477f041742e898824a1d58cc9a33a3f
out="/opt/eclipse/.kura-preserve.retired.$orig"
test ! -e "$out"
mkdir -m 700 "$out"
x=$(stat -c '%d:%i' "$out")
echo "Created independent occupied retirement destination $x"
rc=0
DEBIAN_FRONTEND=noninteractive dpkg --configure kura-core || rc=$?
echo "dpkg configure exit $rc"
test "$rc" = 1
test "$(dpkg-query -W -f '${db:Status-Abbrev}' kura-core)" = 'iF '
python3 - <<'PY'
import json, hashlib
from pathlib import Path
src=Path('/srv/yofc-r138/framework-test.json')
original=json.loads(src.read_bytes())['framework']
p=Path('/opt/eclipse/kura/framework')
assert (p.stat().st_dev,p.stat().st_ino)==(original['dev'],original['inode'])
for name,saved in original['markers'].items():
    f=p/name
    m=f.lstat()
    assert (m.st_dev,m.st_ino,m.st_ctime_ns,hashlib.sha256(f.read_bytes()).hexdigest())==(
        saved['dev'],saved['inode'],saved['ctime'],saved['sha256'])
print('Exchange complete; both original fences visible on original directory',p.stat().st_ino)
PY
test -s "$intent"
test -z "$(ls -A -- "$copy/.old-home/framework")"
test "$(stat -c '%d:%i' "$out")" = "$x"
rmdir -- "$out"
echo "Removed empty injected destination $x"

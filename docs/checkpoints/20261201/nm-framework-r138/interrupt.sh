#!/bin/bash
set -euo pipefail
test "$(hostname)" = yofc-nm-framework-r138-20261203
test "$(stat -c %d:%i /)" = 191:11705118
cd /srv/yofc-r138
key=/opt/eclipse/.kura-preserve
if [[ "$1" == park ]]; then
    target="$key/.old-home/framework/r138-predecessor-only"
    test ! -e "$key/.framework-handoff.json"
else
    test "$1" = successor
    target=/opt/eclipse/kura/framework/config.ini
    test -s "$key/.framework-handoff.json"
fi
test -f "$target"
export DEBIAN_FRONTEND=noninteractive
rc=0
# This mount is private to this invocation of dpkg. The inode and bytes
# stay the same, but Linux refuses to rename the mount point with EBUSY.
unshare --mount --propagation private /bin/bash -ec '
    mount --bind "$1" "$1"
    mountpoint -q "$1"
    exec dpkg --configure kura-core' _ "$target" || rc=$?
echo "dpkg configure exit $rc"
test "$rc" = 1
test "$(dpkg-query -W -f '${db:Status-Abbrev}' kura-core)" = 'iF '
test -s "$key/.framework-handoff.json"
test -d "$key/.framework-prior"
test -d "$key/.old-home/framework"
test "$(systemctl show -P MainPID kura.service)" = 0
test ! -e /var/lib/kura-recovery-launch/selection.json
python3 - <<'PY'
import json
from pathlib import Path
import hashlib
copy=Path('/opt/eclipse/.kura-preserve')
intent=copy/'.framework-handoff.json'
plan=json.loads(intent.read_bytes())
print('Original maintenance',plan['maintenanceId'],'intent digest',hashlib.sha256(intent.read_bytes()).hexdigest())
for root in (copy/'.old-home/framework',Path('/opt/eclipse/kura/framework'),copy/'.framework-prior'):
    print(root,root.stat().st_ino,'names',sorted(p.name for p in root.iterdir()))
PY

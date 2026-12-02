#!/bin/bash
set -euo pipefail
umask 077
b="$PWD/.management-restart-20261201/maintenance-review-r91"
stage=${1:?before or after}
case "$stage" in before|after) ;; *) exit 2 ;; esac
e=${2:-"$b/evidence"}
id=$(awk '/^ID:/{print $2}' "$b/evidence/gateway-id.txt")
test "$(orbctl info "$id" | awk '/^Name:/{print $2}')" = yofc-maintenance-review-r91-20261202
orc() { orbctl run -m "$id" -u root -w / "$@"; }
orc /bin/bash -se -- "$(sed -n '1p' "$e/guest-root.txt")" "$(sed -n '2p' "$e/guest-root.txt")" "$(sed -n '3p' "$e/guest-root.txt")" >"$e/$stage-service-data.txt" <<'GUEST'
set -euo pipefail
test "$(stat -c %d:%i /)" = "$1"
test "$(sha256sum /etc/machine-id | cut -d' ' -f1)" = "$2"
test "$(cat /proc/sys/kernel/random/boot_id)" = "$3"
for unit in kura.service kura-management-agent-v2.service kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket; do
    systemctl is-active "$unit"
    systemctl show -p Id -p MainPID -p ActiveState -p UnitFileState "$unit"
done
state=/var/lib/kura-management-agent-runtime
for path in results.sqlite results.sqlite-wal results.sqlite-shm remote-management.json enrollment/identity.json; do
    if test -f "$state/$path"; then
        stat -c '%d:%i %u:%g %a %s %y %n' "$state/$path"
        printf '%s ' "$path"
        dd if="$state/$path" iflag=noatime status=none | sha256sum | cut -d' ' -f1
    else
        printf '%s absent\n' "$path"
    fi
done
GUEST
orc /usr/bin/python3 /usr/lib/kura-management-console/installer.py agent-maintenance-review >"$e/$stage-review.json"
orc cat /srv/yofc-r91/init.id >"$e/$stage-initialization.id"
python3 - "$e" "$stage" <<'PY'
import json
from pathlib import Path
import sys
b = Path(sys.argv[1])
stage = sys.argv[2]
report = json.loads((b / (stage + '-review.json')).read_text())
assert report['initializationId'] == (b / (stage + '-initialization.id')).read_text().strip()
assert report['identity'] is None and report['remoteEnabled'] is False, report
assert report['executions'] == {}, report
assert len(report['transactions']) == 16 and set(report['transactions'].values()) == {'ABSENT'}, report
PY
if test "$stage" = after; then
    cmp "$e/before-service-data.txt" "$e/after-service-data.txt"
    cmp "$e/before-review.json" "$e/after-review.json"
fi

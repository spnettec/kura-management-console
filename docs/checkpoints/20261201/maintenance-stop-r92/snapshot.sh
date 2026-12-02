#!/bin/bash
set -euo pipefail
umask 077
b="$PWD/.management-restart-20261201/maintenance-stop-r92"
stage=${1:?stage}
case "$stage" in before|unchecked|stopped|granted|activated|unknown) ;; *) exit 2 ;; esac
id=$(awk '/^ID:/{print $2}' "$b/evidence/gateway-id.txt")
test "$(orbctl info "$id" | awk '/^Name:/{print $2}')" = yofc-maintenance-stop-r92-20261202
orbctl run -m "$id" -u root -w / /bin/bash -se -- "$(sed -n '1p' "$b/evidence/guest-root.txt")" "$(sed -n '2p' "$b/evidence/guest-root.txt")" "$(sed -n '3p' "$b/evidence/guest-root.txt")" <<'GUEST' >"$b/evidence/$stage.txt"
set -euo pipefail
test "$(stat -c %d:%i /)" = "$1"
test "$(sha256sum /etc/machine-id | cut -d' ' -f1)" = "$2"
test "$(cat /proc/sys/kernel/random/boot_id)" = "$3"
root=/var/lib/yofc-gateway-maintenance/operations
if test -d "$root"; then
    for f in "$root/"*.json; do
        test ! -f "$f" || cat "$f"
    done
else
    printf 'Maintenance store absent\n'
fi
installer=/usr/lib/kura-management-console/installer.py
python3 "$installer" agent-overview
python3 "$installer" agent-maintenance-active
for unit in kura.service kura-management-agent-v2.service kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket; do
    systemctl show -p Id -p MainPID -p ActiveState -p UnitFileState "$unit"
done
p=$(systemctl show -p MainPID --value kura.service)
if test "$p" != 0; then
    readlink "/proc/$p/exe"
    readlink "/proc/$p/fd/9"
fi
state=/var/lib/kura-management-agent-runtime
for leaf in results.sqlite remote-management.json; do
    dd if="$state/$leaf" iflag=noatime status=none | sha256sum | awk -v p="$leaf" '{print $1,p}'
done
GUEST

#!/bin/bash
set -euo pipefail
umask 077
b="$PWD/.management-restart-20261201/maintenance-review-r91"
g="$b/generation-pair"
e="$g/evidence"
id=$(awk '/^ID:/{print $2}' "$b/evidence/gateway-id.txt")
test "$(orbctl info "$id" | awk '/^Name:/{print $2}')" = yofc-maintenance-review-r91-20261202
test "$(awk '/^State:/{print $2}' "$b/evidence/gateway-parked.txt")" = stopped
test "$(cat "$e/agent-package.exit" "$e/console-package.exit")" = $'0\n0'
orc() { orbctl run -m "$id" -u root -w / "$@"; }
agent=("$g/agent-deb/"*.deb)
console=("$g/console-deb/"*.deb)
test "${#agent[@]}:${#console[@]}" = 1:1
agent_sha=$(shasum -a 256 "${agent[0]}" | cut -d' ' -f1)
console_sha=$(shasum -a 256 "${console[0]}" | cut -d' ' -f1)
case "${1:-}" in
    '')
        orbctl start "$id"
        orc sh -ec 'stat -c %d:%i /; sha256sum /etc/machine-id | cut -d" " -f1; cat /proc/sys/kernel/random/boot_id; cat /etc/debian_version' > "$e/guest-root.txt"
        orc /bin/sh -ec 'umask 077; set -C; cat >/srv/yofc-r91/successor-agent.deb' < "${agent[0]}"
        orc /bin/sh -ec 'umask 077; set -C; cat >/srv/yofc-r91/successor-console.deb' < "${console[0]}"
        ;;
    before-intent|same-unsubmitted-id)
        test "$(orbctl info "$id" | awk '/^State:/{print $2}')" = running
        ;;
    *) exit 2 ;;
esac
test "$(sed -n '1,2p' "$e/guest-root.txt")" = "$(sed -n '1,2p' "$b/evidence/guest-root.txt")"
test "$(sed -n '3p' "$e/guest-root.txt")" != "$(sed -n '3p' "$b/evidence/guest-root.txt")"
orc /bin/bash -se -- "$(sed -n '1p' "$e/guest-root.txt")" "$(sed -n '2p' "$e/guest-root.txt")" "$(sed -n '3p' "$e/guest-root.txt")" "$agent_sha" "$console_sha" "${1:-}" <<'GUEST'
set -euo pipefail
umask 077
test "$(stat -c %d:%i /)" = "$1"
test "$(sha256sum /etc/machine-id | cut -d' ' -f1)" = "$2"
test "$(cat /proc/sys/kernel/random/boot_id)" = "$3"
cd /srv/yofc-r91
printf '%s  successor-agent.deb\n%s  successor-console.deb\n' "$4" "$5" | sha256sum --strict -c -
setup=/usr/lib/kura-management-agent/runtime_setup.py
test ! -e /var/lib/kura-management-agent-admin/.source-update-pending.json
wait_main() {
    for attempt in $(seq 1 45); do
        p=$(systemctl show -p MainPID --value kura.service)
        if test "$(basename "$(readlink /proc/"$p"/exe 2>/dev/null || printf empty)")" = java &&
           test "$(readlink /proc/"$p"/fd/9 2>/dev/null || true)" = /run/kura-key-service/writers/lease.lock; then
            printf 'Main PID %s with writer lease\n' "$p"
            return
        fi
        sleep 1
    done
    return 1
}
if test "$6" = same-unsubmitted-id; then
    operation=$(cat successor.id)
    test ! -e "/var/lib/kura-management-agent-admin/source-updates/$operation"
    sha256sum --strict -c successor-data.sha256
else
    test ! -e successor.id
    systemctl start kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket kura-management-agent-v2.service kura.service
    wait_main
    systemctl stop kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket kura.service kura-management-agent-v2.service
fi
for unit in kura.service kura-management-agent-v2.service; do
    test "$(systemctl show -p MainPID --value "$unit")" = 0
    test "$(systemctl show -p ActiveState --value "$unit")" = inactive
done
state=/var/lib/kura-management-agent-runtime
if test "$6" != same-unsubmitted-id; then
    sha256sum "$state/results.sqlite" "$state/remote-management.json" > successor-data.sha256
    cat /proc/sys/kernel/random/uuid > successor.id
fi
dpkg --compare-versions "$(dpkg-deb -f successor-agent.deb Version)" gt "$(dpkg-query -W -f '${Version}' kura-management-agent)"
dpkg --compare-versions "$(dpkg-deb -f successor-console.deb Version)" gt "$(dpkg-query -W -f '${Version}' kura-management-console-installer)"
printf 'initialization=%s transition=%s\n' "$(cat init.id)" "$(cat successor.id)"
staging=/root/kura-r91-successor
test ! -e "$staging"
install -d -m700 -o root -g root "$staging"
install -m600 -o root -g root successor-agent.deb successor-console.deb "$staging"
python3 -B "$setup" prepare-material-kura-source-update --request-id "$(cat successor.id)" --initialization-id "$(cat init.id)" --package "$staging/successor-agent.deb" --sha256 "$4"
dpkg --unpack "$staging/successor-agent.deb" "$staging/successor-console.deb"
dpkg-query -W -f '${Package}\t${Version}\t${db:Status-Status}\n' kura-management-agent kura-management-console-installer
dpkg --configure kura-management-agent kura-management-console-installer
python3 -B "$setup" complete-source-update --request-id "$(cat successor.id)" --initialization-id "$(cat init.id)"
python3 -B "$setup" source-update-status --request-id "$(cat successor.id)" --initialization-id "$(cat init.id)"
sha256sum --strict -c successor-data.sha256
test -z "$(dpkg --audit)"
test -z "$(dpkg --verify kura-management-agent kura-management-console-installer)"
systemctl start kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket kura-management-agent-v2.service kura.service
systemctl is-active NetworkManager kura-management-agent-v2.service kura.service
wait_main
sha256sum /usr/lib/kura-management-agent/runtime_setup.py /usr/lib/kura-management-console/agent_control.py /usr/share/cockpit/yofc-console-setup/agent-control.js
GUEST

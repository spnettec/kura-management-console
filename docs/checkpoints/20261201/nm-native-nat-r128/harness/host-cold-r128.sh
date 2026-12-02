#!/bin/bash
set -euo pipefail
umask 077
b="$PWD/.management-restart-20261201/nm-native-nat-r128"
vm=$(cat "$b/private/vm")
sshcmd=(bash "$b/control/ssh.sh" root)
if [[ "${1:-}" = --resume-observation ]]; then
    test "$(prlctl list -o uuid --no-header | xargs)" = "$vm"
    test "$(cat "$b/evidence/guest-cold-observe-state-first.exit")" = 1
    test "$("${sshcmd[@]}" cat /proc/sys/kernel/random/boot_id)" = "$(cat "$b/evidence/cold.boot")"
else
    test "$(cat "$b/evidence/uncached-boot-park.exit")" = 0
    test "$(prlctl list -a -i "$vm" | sed -n 's/^State: //p')" = stopped
    test "$(prlctl list -a -i "$vm" | sed -n 's/^Home: //p')" = "$b/parallels/YOFC NM Native Cold ARM64 R128 20261202.pvm/"
    test -z "$(prlctl list -o uuid --no-header | xargs)"
    prlctl start "$vm"
    for i in $(seq 1 45); do
        if "${sshcmd[@]}" true >"$b/evidence/guest-cold-ssh.log" 2>&1; then break; fi
        sleep 1
    done
fi
boot=$("${sshcmd[@]}" cat /proc/sys/kernel/random/boot_id)
old=$(awk '$1=="current-boot"{print $2}' "$b/evidence/new-identity.txt")
machine=$(awk '$1=="new-machine-sha256"{print $2}' "$b/evidence/new-identity.txt")
test "$boot" != "$old"
printf '%s\n' "$boot" >"$b/evidence/cold.boot"
capture() {
    local label=$1 rc=0
    shift
    "$@" > "$b/evidence/$label.log" 2>&1 || rc=$?
    printf '%s\n' "$rc" > "$b/evidence/$label.exit"
    tail -12 "$b/evidence/$label.log" | cut -c1-315
    return "$rc"
}
capture guest-cold-observe "${sshcmd[@]}" bash -s -- "$machine" "$old" < "$b/control/cold-observe-r128.sh"
sed 's/packets-run-3/packets-cold/g' "$b/inputs/multiwan-packets.py" >"$b/control/multiwan-packets-cold.py"
COPYFILE_DISABLE=1 tar --no-xattrs -C "$b/control" -cf - bind-packet-peers.sh packet-wire-destination.sh multiwan-packets-cold.py |
    "${sshcmd[@]}" tar --no-xattrs --no-same-owner -xf - -C /srv/yofc-r128
capture guest-cold-bind "${sshcmd[@]}" bash -s < "$b/control/cold-bind-endpoints.sh"
rc=0
capture guest-cold-packets "${sshcmd[@]}" bash -ec 'cd /srv/yofc-r128; exec python3 -B multiwan-packets-cold.py' || rc=$?
mkdir -m700 "$b/evidence/packets-cold"
"${sshcmd[@]}" tar -cf - -C /srv/yofc-r128/evidence packets-cold > "$b/private/guest-packets-cold.tar"
tar -xf "$b/private/guest-packets-cold.tar" --strip-components=1 -C "$b/evidence/packets-cold"
"${sshcmd[@]}" cat /srv/yofc-r128/evidence/cold-nat-table.json >"$b/evidence/cold-nat-table.json"
exit "$rc"

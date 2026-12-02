#!/bin/bash
set -euo pipefail
umask 077
r="$PWD/.management-restart-20261201/nm-native-cold-r121"
vm=$(cat "$r/private/vm")
test "$vm" = "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["parallels"]["id"])' "$r/evidence/clone-after-restore.log")"
home=$(sed -n 's/^Home: //p' "$r/private/clone-info.txt" | sed 's#/$##')
test "$(prlctl list -a -i "$vm" | sed -n 's/^State: //p')" = running
cold=$(awk '$1=="cold-boot"{print $2; exit}' "$r/evidence/guest-cold.log")
machine=$(awk '$1=="new-machine-sha256"{print $2}' "$r/evidence/new-identity.txt")
first=$(awk '$1=="current-boot"{print $2}' "$r/evidence/new-identity.txt")
test -n "$cold" && test "$cold" != "$first"
root=$(awk '$1=="System"&&$2=="Root"{print $3}' "$r/evidence/guest-prepare-cold.log")
test -n "$root"
hyp="$home/parallels.log"
before=$(wc -l < "$hyp")
bash "$r/control/ssh.sh" root bash -ec '
    test "$(hostname)" = yofc-nm-native-cold-r121-20261202
    test "$(cat /proc/sys/kernel/random/boot_id)" = "$1"
    test "$(sha256sum /etc/machine-id | cut -d " " -f 1)" = "$2"
    test "$(stat -c "%d:%i" /)" = "$3"
    systemctl poweroff --no-block
' park "$cold" "$machine" "$root"
for i in $(seq 1 120); do
    if test "$(prlctl list -a -i "$vm" | sed -n 's/^State: //p')" = stopped; then break; fi
    sleep 1
done
bash "$r/control/park.sh" --verify-stopped
grep -E 'PSCI: shutdown requested!|VM successfully stopped' "$hyp" | tail -2 >"$r/evidence/cold-hypervisor-stop.log"
grep -qF 'PSCI: shutdown requested!' "$r/evidence/cold-hypervisor-stop.log"
grep -qF 'VM successfully stopped' "$r/evidence/cold-hypervisor-stop.log"

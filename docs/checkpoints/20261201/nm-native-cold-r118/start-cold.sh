#!/bin/bash
set -euo pipefail
umask 077
r="$PWD/.management-restart-20261201/nm-native-cold-r118"
test "$(cat "$r/evidence/first-park.exit")" = 0
test -s "$r/evidence/first-hypervisor-stop.log"
grep -q 'PSCI: shutdown requested!' "$r/evidence/first-hypervisor-stop.log"
vm=$(cat "$r/private/vm")
test "$vm" = '{40475bcb-6229-441e-b7a0-4c8572820ecb}'
test "$(prlctl list -a -i "$vm" | sed -n 's/^State: //p')" = stopped
test "$(prlctl list -a -i "$vm" | sed -n 's/^Home: //p')" = "$r/parallels/YOFC NM Native Cold ARM64 R118 20261202.pvm/"
test -z "$(prlctl list -o uuid,status,name --no-header | awk '/YOFC/{print}')"
first=$(awk '$1=="current-boot"{print $2}' "$r/evidence/new-identity.txt")
machine=$(awk '$1=="new-machine-sha256"{print $2}' "$r/evidence/new-identity.txt")
system=$(awk '$1=="System"&&$2=="Root"{print $3}' "$r/evidence/guest-prepare-cold.log")
writer=$(awk '$1=="Writer"&&$2=="Root"{print $3}' "$r/evidence/guest-prepare-cold.log")
op=$(awk '$1=="Staged"&&$2=="next"{print $7}' "$r/evidence/guest-prepare-cold.log")
lease=$(awk '$2 ~ /\/nm-ownership\//{print $1}' "$r/evidence/guest-prepare-cold.log")
receipt=$(awk '$2 ~ /\/nm\/history\//{print $1}' "$r/evidence/guest-prepare-cold.log")
for value in "$first" "$machine" "$system" "$writer" "$op" "$lease" "$receipt"; do test -n "$value"; done
printf 'VM %s\nOld boot %s\nOriginal operation %s\n' "$vm" "$first" "$op"
prlctl start "$vm"
up=0
for i in $(seq 1 18); do
    if bash "$r/control/ssh.sh" root true >"$r/evidence/cold-pinned-ssh.log" 2>&1; then
        up=1
        break
    fi
    sleep 2
done
test "$up" = 1
rc=0
bash "$r/control/ssh.sh" root bash -s -- "$first" "$machine" "$system" "$writer" "$op" "$lease" "$receipt" \
    <"$r/control/cold-observe.sh" >"$r/evidence/guest-cold.log" 2>&1 || rc=$?
printf '%s\n' "$rc" >"$r/evidence/guest-cold.exit"
tail -30 "$r/evidence/guest-cold.log"
exit "$rc"

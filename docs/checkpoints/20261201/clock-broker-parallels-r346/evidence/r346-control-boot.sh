#!/bin/bash
# After the unattended install powers the VM off: detach the ISO, boot from disk, find the guest by its MAC on the
# Parallels shared network, pin its host key, record the identity.
set -euo pipefail
S=/Users/heyoulin/iot-kura-develop/git/.management-restart-20261201/clock-broker-parallels-r346; R="$S/control/record.sh"
id=$(cat "$S/private/vm"); mac=$(tr 'A-F' 'a-f' < "$S/private/mac")
for i in $(seq 1 240); do test "$(prlctl list -o status --no-header "$id" | tr -d ' ')" = stopped && break; sleep 5; done
prlctl list -o status,name --no-header | head -1
$R parallels-detach prlctl set "$id" --device-set cdrom0 --disconnect
$R parallels-disk-bootorder prlctl set "$id" --device-bootorder "hdd0 cdrom0"
$R parallels-disk-start prlctl start "$id"
lmac=$(printf "%s" "$mac" | sed "s/\(..\)/\1:/g;s/:$//;s/\b0\([0-9a-f]\):/\1:/g")
ip=$(bash "$S/control/find-guest.sh" "$S/private/mac"); test -n "$ip"
echo "guest $mac -> $ip" | tee "$S/evidence/guest-address.txt"; printf '%s\n' "$ip" > "$S/private/ip"
ssh-keyscan -T 8 -t ed25519 "$ip" 2>/dev/null > "$S/private/host-key.scan"; test -s "$S/private/host-key.scan"
sort -u -k3 "$S/private/host-key.scan" | awk '{print $1" "$2" "$3}' > "$S/private/known_hosts"
ssh-keygen -lf "$S/private/known_hosts" | tee "$S/evidence/host-key-pinned.txt"
printf 'started-from-disk %s\n' "$(date -u +%FT%TZ)" > "$S/evidence/disk-boot-started.txt"

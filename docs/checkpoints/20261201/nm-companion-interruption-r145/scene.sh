#!/bin/bash
set -euo pipefail
umask 077
b="$PWD/.management-restart-20261201/nm-companion-interruption-r145"
phase=current
pkg="$PWD/.management-restart-20261201/nm-companion-removal-r144b"
name=yofc-nm-removal-r145
d=(docker --context orbstack)
image=sha256:3e3a89410d6117da4131929d92e4d91e56bb0c13f151ae1dcb120b505c142643
id=$("${d[@]}" create --name "$name" --hostname "$name" --cgroupns private --network none --memory 600m --cpus 1 --tmpfs /run --tmpfs /run/lock --tmpfs /tmp --cap-add SYS_ADMIN --cap-add NET_ADMIN --entrypoint /bin/sh "$image" -ec 'test "$(cat /proc/self/cgroup)" = "0::/"; mount -o remount,rw /sys/fs/cgroup; exec /sbin/init --log-target=console')
echo "$id" > "$b/evidence/$phase.id"
uuidgen | tr -d '-' | tr '[:upper:]' '[:lower:]' > "$b/private/$phase.machine-id"
"${d[@]}" cp "$b/private/$phase.machine-id" "$id:/etc/machine-id"
"${d[@]}" cp "$pkg"/agent-deb/*.deb "$id:/srv/agent.deb"
"${d[@]}" cp "$pkg"/observer-deb/*.deb "$id:/srv/observer.deb"
"${d[@]}" cp .management-restart-20261201/nm-framework-r138/deps/nftables_1.1.3-1_arm64.deb "$id:/srv/nft.deb"
"${d[@]}" start "$id"
for ((i=0;i<40;i++)); do "${d[@]}" exec "$id" systemctl is-active --quiet NetworkManager && break; sleep .5; done
"${d[@]}" exec "$id" bash -ec '
set -euo pipefail
cd /srv
test "$(hostname)" = "$1"
test "$(sha256sum /etc/machine-id | cut -d" " -f1)" = "$2"
test -z "$(findmnt -nr -S /dev/sda1 -T /srv | head -1)"
stat -c "Root %d:%i" /
sha256sum /etc/machine-id *.deb
sha256sum -c <<SUM
df83d7c9b07a849208c6a3f6ef181dad68d5130ff5367c3d71a1a027f360e51c  agent.deb
65365ed1daa59ed8dac1b67b9d01b57822faae50b7fb8ffb38c59e54843f7ddb  observer.deb
6cced5fccfbd80a25dfbd4bd17cc16372d08cb76c9d1159532ba0f668aa77c37  nft.deb
SUM
dpkg -i nft.deb agent.deb
op=$(cat /proc/sys/kernel/random/uuid)
/usr/sbin/kura-agent-setup initialize --request-id "$op"
/usr/sbin/kura-agent-setup provision-nm-writer-root --initialization-id "$op"
systemctl enable --now kura-management-agent-v2.service
dpkg -i observer.deb
systemctl enable --now kura-management-nm-observer.socket kura-management-nm-writer.socket kura-management-nm-firewall-boot.service
systemctl is-active NetworkManager kura-management-agent-v2.service kura-management-nm-writer.socket kura-management-nm-observer.socket
dpkg --audit
' sh "$name" "$(shasum -a256 "$b/private/$phase.machine-id" | cut -d' ' -f1)"

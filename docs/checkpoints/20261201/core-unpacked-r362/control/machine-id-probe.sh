#!/bin/bash
set -uo pipefail
cd /Users/heyoulin/iot-kura-develop/git
d=(docker --context orbstack)
image=sha256:3e3a89410d6117da4131929d92e4d91e56bb0c13f151ae1dcb120b505c142643
name=yofc-probe-machine-id-20261207
if "${d[@]}" container inspect "$name" >/dev/null 2>&1; then echo "probe container exists already"; exit 1; fi
id=$("${d[@]}" create --name "$name" --hostname "$name" --label org.yofc.kura.fixture=probe-machine-id --network none --cgroupns private --cap-add SYS_ADMIN --cap-add NET_ADMIN --cap-add SYS_PTRACE --tmpfs /run --tmpfs /run/lock --tmpfs /tmp:rw,nosuid,nodev,exec --memory 1900m --cpus 1.5 -t --entrypoint /bin/sh "$image" -ec 'mount --bind /proc/sys/net /proc/sys/net; mount -o remount,bind,rw /proc/sys/net; mount --make-shared /run; mount -o remount,rw /sys/fs/cgroup; exec /sbin/init --log-target=console')
echo "created $id"
echo "--- machine-id in the fresh container before any copy:"
"${d[@]}" cp "$id:/etc/machine-id" - | tar xO | od -c | head -3
"${d[@]}" cp - "$id:/" < .management-restart-20261201/core-unpacked-r362/private/identity.tar; echo "cp rc=$?"
echo "--- after docker cp from the R362 identity tar, before start:"
"${d[@]}" cp "$id:/etc/machine-id" - | tar xO | od -c | head -3
"${d[@]}" start "$id" >/dev/null
for i in $(seq 1 45); do "${d[@]}" exec "$id" systemctl is-active --quiet dbus 2>/dev/null && break; sleep 1; done
echo "--- after start:"
"${d[@]}" exec "$id" sh -ec 'cat /etc/machine-id; ls -la /etc/machine-id; sha256sum /etc/machine-id'
"${d[@]}" rm -f "$name" >/dev/null; echo "removed probe container"

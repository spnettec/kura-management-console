#!/bin/bash
set -euo pipefail
umask 077
b="$PWD/.management-restart-20261201/component-install-interrupt-r355"
e="$b/evidence"
d=(docker --context orbstack)
image=sha256:3e3a89410d6117da4131929d92e4d91e56bb0c13f151ae1dcb120b505c142643
name=yofc-component-install-interrupt-r355-20261207
test "$("${d[@]}" image inspect --format '{{.Architecture}}' "$image")" = arm64
if [[ "$1" == create ]]; then
    ! "${d[@]}" container inspect "$name" >/dev/null 2>&1 || exit 45
    test ! -e "$e/id"
    "${d[@]}" ps --format '{{.ID}} {{.Names}}' > "$e/before-docker"
    orbctl list --running > "$e/before-orb"
    prlctl list -o uuid --no-header > "$e/before-parallels"
    "${d[@]}" create --name "$name" --hostname "$name" --label org.yofc.kura.fixture=r355-component-install-interrupt \
        --network none --cgroupns private --cap-add SYS_ADMIN --cap-add NET_ADMIN --cap-add SYS_PTRACE --tmpfs /run --tmpfs /run/lock \
        --tmpfs /tmp:rw,nosuid,nodev,exec --memory 1900m --cpus 1.5 -t --entrypoint /bin/sh "$image" -ec '
        test "$(cat /proc/self/cgroup)" = "0::/"
        test "$(findmnt -n -o PROPAGATION /)" = private
        test "$(findmnt -n -o FSTYPE /run)" = tmpfs
        test "$(findmnt -n -o PROPAGATION /proc/sys)" = private
        test "$(readlink /proc/self/ns/net)" = "$(readlink /proc/1/ns/net)"
        mount --bind /proc/sys/net /proc/sys/net
        mount -o remount,bind,rw /proc/sys/net
        mount --make-shared /run
        mount -o remount,rw /sys/fs/cgroup
        exec /sbin/init --log-target=console' > "$e/id"
fi
id=$(cat "$e/id")
[[ "$id" =~ ^[0-9a-f]{64}$ ]]
fmt='{{.Id}} {{.Name}} {{.Image}} {{.HostConfig.NetworkMode}} {{.HostConfig.CgroupnsMode}} {{.HostConfig.Privileged}} {{index .Config.Labels "org.yofc.kura.fixture"}}'
test "$("${d[@]}" inspect --format "$fmt" "$id")" = "$id /$name $image none private false r355-component-install-interrupt"
test "$("${d[@]}" inspect --format '{{json .Mounts}}' "$id")" = '[]'
g=("${d[@]}" exec -i "$id")
if [[ "$1" == create ]]; then
    "${d[@]}" cp - "$id:/" < "$b/private/identity.tar"
    "${d[@]}" start "$id"
    for attempt in {1..45}; do "${g[@]}" systemctl is-active --quiet dbus && break; sleep 1; done
    "${g[@]}" bash -ec 'set -e; systemctl is-active dbus; cat /etc/debian_version; dpkg --print-architecture; readlink /proc/1/exe; hostname; stat -c "Root %d:%i" /; sha256sum /etc/machine-id; test ! -e /opt/eclipse/kura; test ! -e /var/lib/kura-management-nm-writer; install -d -m 700 /srv/yofc-r355'
elif [[ "$1" == park ]]; then
    "${g[@]}" systemctl poweroff --no-block
    for attempt in {1..145}; do test "$("${d[@]}" inspect --format '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
    test "$("${d[@]}" inspect --format '{{.State.Status}}' "$id")" = exited
    "${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort | diff - <(sort "$e/before-docker")
    orbctl list --running | diff - "$e/before-orb"
    prlctl list -o uuid --no-header | diff - "$e/before-parallels"
fi

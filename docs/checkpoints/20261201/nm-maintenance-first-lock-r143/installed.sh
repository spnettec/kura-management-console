#!/bin/bash
set -eu
umask 077
b="$PWD/.management-restart-20261201/nm-maintenance-first-lock-r143"
phase=$1
case "$phase" in
    prior) deb=$(echo "$PWD"/.management-restart-20261201/nm-native-handback-r137/agent-deb/*.deb);;
    current) deb=$(echo "$b"/agent-deb/*.deb);;
    *) exit 2;;
esac
d=(docker --context orbstack)
image=sha256:3e3a89410d6117da4131929d92e4d91e56bb0c13f151ae1dcb120b505c142643
id=$("${d[@]}" create --name "yofc-nm-r143-$phase" --hostname "yofc-nm-r143-$phase" --network none --memory 176m --cpus 1 --entrypoint /bin/bash "$image" -ec '
    test ! -e /var/lib/kura-management-nm-writer
    dpkg -i /tmp/agent.deb
    dpkg-query -W -f "\${Status} \${Version}\n" kura-management-agent
    test -z "$(dpkg --audit)"
    sha256sum /usr/bin/yofc-management-agent /tmp/agent.deb
    exec python3 -B /tmp/read.py')
printf '%s\n' "$id" > "$b/evidence/$phase.id"
"${d[@]}" cp "$deb" "$id:/tmp/agent.deb"
"${d[@]}" cp "$b/control/check-installed.py" "$id:/tmp/read.py"
"${d[@]}" start -a "$id"

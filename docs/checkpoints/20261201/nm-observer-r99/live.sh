#!/bin/bash
set -euo pipefail
test "$(hostname)" = yofc-nm-observer-r99-20261202
umask 077
export DEBIAN_FRONTEND=noninteractive
cd /srv/yofc-r99
evidence=/srv/yofc-r99/evidence
mkdir -m700 "$evidence"
socket=kura-management-nm-observer.socket
config=/etc/kura-management-nm-observer/config.json
probe() { python3 -B probe.py "$1"; }
stat_agent() {
    local pid
    pid=$(systemctl show -p MainPID --value kura-management-agent-v2.service)
    test "$pid" != 0
    test "$(readlink /proc/"$pid"/exe)" = /usr/bin/yofc-management-agent
    printf '%s\n' "$pid"
    awk '/^Uid:|^NoNewPrivs:|^CapEff:|^CapBnd:/' "/proc/$pid/status"
}
observe_network() {
    systemctl show -p MainPID NetworkManager.service
    nmcli -t -f NAME,UUID,TYPE,DEVICE connection show --active
    ip -j route show table main
}
stat_agent > "$evidence/agent-before.txt"
observe_network > "$evidence/network-before.txt"
busctl --system get-property org.freedesktop.NetworkManager /org/freedesktop/NetworkManager org.freedesktop.NetworkManager Version > "$evidence/networkmanager-version.txt"
systemctl start "$socket"
stat -c '%u:%g %a %F %n' /run/kura-management-nm-observer.sock > "$evidence/broker-socket.txt"
probe absent > "$evidence/no-scope.json"
install -m700 -d /etc/kura-management-nm-observer
install -m600 /usr/share/doc/kura-management-nm-observer/config.json.example "$config"
probe review > "$evidence/live.json"
probe outsider > "$evidence/direct-root-refused.json"
install -m755 probe.py /run/r99-uid-probe.py
runuser -u kura-management-agent -- /usr/bin/python3 -B /run/r99-uid-probe.py outsider > "$evidence/direct-agent-uid-refused.json"
mv "$config" "$config.original"
for setting in '"busAddress":"unix:path=/run/dbus/system_bus_socket"' '"writeEnabled":true'; do
    printf '{"schemaVersion":1,"interfaces":["eth0"],%s}\n' "$setting" > "$config"
    case "$setting" in *busAddress*) name=custom-bus ;; *) name=write-opt-in ;; esac
    probe blocked > "$evidence/$name-refused.json"
done
mv -f -- "$config.original" "$config"
stat -c '%d:%i %u:%g %a %s %n' "$config" > "$evidence/config-before.stat"
sha256sum "$config" > "$evidence/config-before.sha256"
dpkg --remove kura-management-nm-observer > "$evidence/remove.log" 2>&1
test ! -e /run/kura-management-nm-observer.sock
probe absent > "$evidence/removed.json"
apt-get -o Acquire::ForceIPv4=true install -y ./observer.deb > "$evidence/reinstall.log" 2>&1
test ! -e /run/kura-management-nm-observer.sock
test "$(systemctl is-enabled "$socket" || :)" = disabled
sha256sum -c "$evidence/config-before.sha256"
stat -c '%d:%i %u:%g %a %s %n' "$config" | cmp - "$evidence/config-before.stat"
systemctl start "$socket"
probe review > "$evidence/reinstalled.json"
dpkg --purge kura-management-nm-observer > "$evidence/purge.log" 2>&1
test ! -e /run/kura-management-nm-observer.sock
probe absent > "$evidence/purged.json"
sha256sum -c "$evidence/config-before.sha256"
stat -c '%d:%i %u:%g %a %s %n' "$config" | cmp - "$evidence/config-before.stat"
test -z "$(dpkg --audit)"
test -z "$(dpkg --verify kura-management-agent)"
stat_agent > "$evidence/agent-after.txt"
observe_network > "$evidence/network-after.txt"
cmp "$evidence/agent-before.txt" "$evidence/agent-after.txt"
cmp "$evidence/network-before.txt" "$evidence/network-after.txt"
journalctl -b --no-pager -g 'FORBIDDEN: native NM observer' > "$evidence/peer-refusal.log"
grep 'FORBIDDEN: native NM observer accepts only the Agent UID' "$evidence/peer-refusal.log"
grep 'FORBIDDEN: native NM observer requires the installed Agent service' "$evidence/peer-refusal.log"
python3 - "$evidence" <<'PY'
import json, sys
from pathlib import Path
d=Path(sys.argv[1])
first=json.loads((d/'live.json').read_text())['inspect']['sourceDigest']
last=json.loads((d/'reinstalled.json').read_text())['inspect']['sourceDigest']
assert first==last
print('Same original NM source after separate removal and reinstallation.')
PY

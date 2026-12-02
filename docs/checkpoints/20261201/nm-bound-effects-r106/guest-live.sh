#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-bound-effects-r106-20261202
test "$(dpkg --print-architecture)" = arm64
cd /srv/yofc-r106
sha256sum --strict -c nm-linux-test.sha256
sha256sum --strict -c inputs.sha256
primary=$(cat primary)
secondary=$(cat secondary)
test "$primary" != "$secondary"
test "$(nmcli -g GENERAL.NM-MANAGED device show "$primary")" = no
test "$(nmcli -g GENERAL.NM-MANAGED device show "$secondary")" = yes
test -z "$(dpkg --audit)"
test -z "$(dpkg --verify kura-management-agent kura-management-nm-observer)"
nm=org.freedesktop.NetworkManager
checkpoints() { busctl --system get-property "$nm" /org/freedesktop/NetworkManager "$nm" Checkpoints; }
route_unchanged() { ip -j route show dev "$primary" | cmp - evidence/primary-pre-config.json; }
add_profile() {
    local profile="$1"
    ! nmcli connection show "$profile" >/dev/null 2>&1
    nmcli connection add type ethernet ifname "$secondary" con-name "$profile" connection.autoconnect no \
        ipv4.method manual ipv4.addresses 192.0.2.10/24 ipv4.never-default yes \
        ipv4.ignore-auto-dns yes ipv4.ignore-auto-routes yes ipv6.method disabled
    nmcli -w 25 connection up id "$profile" ifname "$secondary"
    nmcli -g connection.uuid,ipv4.addresses connection show "$profile"
    route_unchanged
}
dpkg-query -W -f '${Package}\t${Version}\t${db:Status-Status}\n' kura-management-agent kura-management-nm-observer network-manager
stat -c 'System Root %d:%i' /
cat /proc/sys/kernel/random/boot_id
./nm-linux-test --test-threads=1 system_change::tests > evidence/linux-lock.log 2>&1
cat evidence/linux-lock.log
install -d -m700 /etc/kura-management-nm-observer
test ! -e /etc/kura-management-nm-observer/config.json
printf '{"schemaVersion":1,"interfaces":["%s"]}\n' "$secondary" > /etc/kura-management-nm-observer/config.json
systemctl start kura-management-nm-observer.socket
add_profile r106-positive
first_uuid=$(nmcli -g connection.uuid connection show r106-positive)
python3 -B observer-probe.py live "$secondary" "$first_uuid" > evidence/installed-observer.json
KURA_NM_WIRED_TEST_ROOT=/srv/yofc-r106/positive KURA_NM_WIRED_TEST_INTERFACE="$secondary" \
    RUST_BACKTRACE=1 ./nm-linux-test --ignored --exact nm::mutation::live_tests::typed_mutations_use_the_real_wired_profile_and_checkpoint --nocapture
test "$(nmcli -g ipv4.addresses connection show r106-positive)" = '192.0.2.30/24'
test "$(checkpoints)" = 'ao 0'
add_profile r106-replaced-lock
second_uuid=$(nmcli -g connection.uuid connection show r106-replaced-lock)
test "$first_uuid" != "$second_uuid"
KURA_NM_WIRED_TEST_ROOT=/srv/yofc-r106/replaced-lock KURA_NM_WIRED_TEST_INTERFACE="$secondary" \
    RUST_BACKTRACE=1 ./nm-linux-test --ignored --exact nm::coordinator::live_lock_tests::replaced_lock_preserves_the_original_intent_and_real_network --nocapture
test "$(checkpoints)" = 'ao 0'
test "$(nmcli -g ipv4.addresses connection show r106-replaced-lock)" = '192.0.2.10/24'
test "$(nmcli -g ipv4.addresses connection show r106-positive)" = '192.0.2.30/24'
route_unchanged
stat -c '%d:%i %a %U:%G %n' replaced-lock/original.lock replaced-lock/system-change.lock
ip -j -4 addr show dev "$secondary"
nmcli -f NAME,UUID,FILENAME,TYPE,DEVICE connection show --active
dpkg --audit

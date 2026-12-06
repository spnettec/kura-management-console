#!/bin/bash
# Stream the two release-tag packages and the guest scripts in, then record the guest identity.
set -euo pipefail
S=/Users/heyoulin/iot-kura-develop/git/.management-restart-20261201/clock-broker-parallels-r346; R="$S/control/record.sh"
ip=$(cat "$S/private/ip")
ssh=(ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o "UserKnownHostsFile=$S/private/known_hosts" -o GlobalKnownHostsFile=/dev/null -o IdentitiesOnly=yes -o ConnectTimeout=10 -i "$S/private/r346-ssh" "r346ops@$ip")
"${ssh[@]}" sudo -n /bin/bash -s <<'G'
set -euo pipefail
test "$(hostname)" = yofc-clock-r346; test ! -e /srv/yofc-r346; test ! -e /opt/eclipse/kura
install -d -m 700 /srv/yofc-r346; cd /srv/yofc-r346
echo "== boot"; cat /proc/sys/kernel/random/boot_id > boot.before; stat -c "%d:%i" / > root; sha256sum /etc/machine-id > machine.sha256
. /etc/os-release; echo "$PRETTY_NAME  $(uname -rm)  virt=$(systemd-detect-virt)"
ip -br addr | grep -v "^lo"; ip route | head -3
G
base=/Users/heyoulin/iot-kura-develop/git/.management-restart-20261201
printf '%s  core.deb\n%s  networking.deb\n' 563cf2f18912957faceb17f72f34d0ea7d94d70c1d3dd563ab3eb4c80598afaa ba1e18b5dd10c285d8e8c91ef7ae38e5a8ef573be08960342af787b862ff36d3 > "$S/control/packages.sha256"
tar -cf - -C "$base/nm-handback-dropin-r291/artifacts" kura_6.0.0+api2~git20261205025458.a04b2f5-1_arm64.deb -C "$base/nm-owned-services-r297/artifacts" networking-r297.deb \
    -C "$S/control" packages.sha256 guest-install.sh guest-baseline.sh guest-clock.sh guest-restore.sh clock-session.sh ntp-server.py prepare-request.py \
    | "${ssh[@]}" sudo -n /bin/tar -xf - -C /srv/yofc-r346
"${ssh[@]}" sudo -n /bin/bash -s <<'G'
set -euo pipefail; cd /srv/yofc-r346; chown -R root:root .; chmod 600 *.deb; mv kura_6.0.0+api2~git20261205025458.a04b2f5-1_arm64.deb core.deb; mv networking-r297.deb networking.deb
sha256sum --strict -c packages.sha256; dpkg-deb -f core.deb Package Version; dpkg-deb -f networking.deb Package Version
G

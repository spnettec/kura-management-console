#!/bin/bash
set -euo pipefail
umask 077
export DEBIAN_FRONTEND=noninteractive
test "$(hostname)" = yofc-nm-native-startup-r116-20261202
cd /srv/yofc-r116
test "$(dpkg --print-architecture)" = arm64
test "$(getent ahostsv4 "$(hostname)" | awk 'NR==1{print $1}')" = 127.0.1.1
test -s primary
test -s secondary
test -s evidence/primary-pre-config.json
test ! -e /opt/eclipse/kura
sha256sum --strict -c core-pair.sha256
apt-get -o Acquire::ForceIPv4=true -o Acquire::Retries=3 -o Dpkg::Lock::Timeout=60 install -y ./kura-core.deb ./kura-networking.deb
systemctl stop kura.service kura-management-agent-v2.service
test -z "$(dpkg --audit)"
test ! -e /var/lib/kura-management-agent/nm-ownership
printf '%s\n' "$(cat /proc/sys/kernel/random/uuid)" > peer.id
/usr/sbin/kura-agent-setup authorize-kura-peer --request-id "$(cat peer.id)"
primary=$(cat primary)
test "$(nmcli -g GENERAL.NM-MANAGED device show "$primary")" = no
test "$(systemctl is-enabled firewall.service || :)" = disabled
test "$(systemctl is-active firewall.service || :)" = inactive
test "$(getent ahostsv4 "$(hostname)" | awk 'NR==1{print $1}')" = 127.0.1.1
for f in /etc/sysconfig/iptables /etc/sysconfig/ip6tables /etc/init.d/firewall_cust /etc/kura/firewall-owner-agent /etc/kura/network-owner-agent /var/lib/kura-legacy-firewall/boot-restore/pending.json; do
    test ! -e "$f" && test ! -L "$f"
done
test -z "$(find /var/lib/kura-legacy-firewall/publication -maxdepth 1 -mindepth 1 -print -quit)"
peer=$(ss -Hnt state established '( sport = :22 )' | awk 'NR==1 {sub(/:[0-9]+$/,"",$NF); print $NF}')
python3 - "$peer" <<'PY'
import ipaddress,sys
ipaddress.IPv4Address(sys.argv[1])
PY
rule=(-i "$primary" -s "$peer/32" -p tcp --dport 22 -m comment --comment r116-local-test-ssh -j ACCEPT)
! iptables -w -C INPUT "${rule[@]}" 2>/dev/null
iptables -w -I INPUT 1 "${rule[@]}"
iptables -w -C INPUT "${rule[@]}"
printf "Installed and verified test-only pinned SSH ingress before firewall startup\n"
systemctl start firewall.service
systemctl show firewall.service -p Result -p ExecMainStatus -p ActiveState
find /var/lib/kura-legacy-firewall/boot-restore -maxdepth 1 -type f -printf '%f\n' | sort
test ! -e /etc/kura-startup/nm-owner.jvm.args
test ! -e /etc/kura-startup/nm-native-ownership-profile.json
test ! -e /etc/systemd/system/kura.service.d/60-kura-nm-startup.conf
install -d -o root -g root -m755 /etc/kura-startup
profile="profile-$(cat /proc/sys/kernel/random/uuid)"
printf '%s\n' "$profile" > source-profile.id
printf '%s\n' '-Dkura.home=/opt/eclipse/kura' "-Dkura.management.ordinary.profile.id=$profile" \
    '-Dkura.management.ordinary.verification.enabled=true' >/etc/kura-startup/nm-owner.jvm.args
chmod 644 /etc/kura-startup/nm-owner.jvm.args
systemctl show -p FragmentPath,DropInPaths,Environment,UnsetEnvironment kura.service
test "$(systemctl show -P FragmentPath kura.service)" = /usr/lib/systemd/system/kura.service
test "$(systemctl show -P DropInPaths kura.service)" = /usr/lib/systemd/system/kura.service.d/kura-networking.conf
grep -Fx 'Environment=KURA_NM_STARTUP_ARGS=/etc/kura-startup/nm-owner.jvm.args' /usr/lib/systemd/system/kura.service
systemctl start kura-management-agent-v2.service kura.service
systemctl show -p ExecStartPre kura-management-agent-v2.service
systemctl start kura-management-nm-writer.socket
python3 -B current-probe.py
python3 -I -B - <<'PYPAIR'
from pathlib import Path
import json
import sys
base = Path('/usr/libexec/kura-firewall-publish')
sys.path.insert(0, str(base))
from kura_journal_export import paired_unit
manifest = json.loads((base/'cohort.json').read_text())
unit = paired_unit('kura.service', 'kura.service', manifest['mainUnitSha256'],
                   ('MainPID','ControlPID','ActiveState'), main=True)
assert int(unit['MainPID']) > 1 and unit['ActiveState'] == 'active'
print('Installed Core firewall cohort accepts the actual vendor unit')
PYPAIR

for attempt in $(seq 1 40); do
    if test -s /var/lib/kura-legacy-firewall/rules/iptables && test -s /var/lib/kura-legacy-firewall/rules/ip6tables; then break; fi
    sleep 1
done
test -s /var/lib/kura-legacy-firewall/rules/iptables
test -s /var/lib/kura-legacy-firewall/rules/ip6tables
iptables -w -S input-kura | grep -qE -- '--dport 22.*-j ACCEPT'
iptables -w -D INPUT "${rule[@]}"
! iptables -w -S INPUT | grep -q r116-local-test-ssh
printf 'Removed this test SSH rule after the installed SSH safety rule took effect\n'
main=$(systemctl show -P MainPID kura.service)
agent=$(systemctl show -P MainPID kura-management-agent-v2.service)
test "$(basename "$(readlink /proc/"$main"/exe)")" = java
test "$(readlink /proc/"$main"/fd/9)" = /run/kura-key-service/writers/lease.lock
test "$(awk '/^CapEff:/{print $2}' /proc/"$agent"/status)" = 0000000000000000
test "$(awk '/^NoNewPrivs:/{print $2}' /proc/"$agent"/status)" = 1
printf 'Kura Main %s; Agent %s\n' "$main" "$agent"
awk '/^Uid:|^CapEff:|^NoNewPrivs:/' "/proc/$agent/status"
dpkg-query -W -f '${Package}\t${Version}\t${db:Status-Status}\n' kura-management-agent kura-management-nm-observer kura-core kura-networking network-manager openjdk-21-jre-headless
sha256sum /usr/bin/yofc-management-agent "/proc/$agent/exe" /opt/eclipse/kura/bin/gen_config_ini.sh \
    /usr/share/kura-management-agent/java/org.eclipse.kura.management.bridge.jar \
    /opt/eclipse/kura/plugins/3s/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar \
    /var/lib/kura-legacy-firewall/rules/{iptables,ip6tables}
ip -j route show dev "$primary" | cmp - evidence/primary-pre-config.json
printf 'Original ordinary source profile %s\n' "$(cat source-profile.id)"
tr '\0' '\n' </proc/"$main"/cmdline >evidence/original-cmdline.raw
if grep -Fxq -- '@/etc/kura-startup/nm-owner.jvm.args' evidence/original-cmdline.raw; then
    printf 'Core Main consumes installed ordinary JVM argument file\n'
else
    grep -Fx -- "-Dkura.management.ordinary.profile.id=$(cat source-profile.id)" evidence/original-cmdline.raw
    grep -Fx -- '-Dkura.management.ordinary.verification.enabled=true' evidence/original-cmdline.raw
fi

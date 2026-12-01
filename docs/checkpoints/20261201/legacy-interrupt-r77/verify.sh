#!/bin/sh
set -eu
umask 077
test "$(hostname)" = yofc-legacy-interrupt-r77-20261202
r=.management-restart-20261201/legacy-interrupt-r77
b=.management-restart-20261201/release-r37
out=/var/tmp/r77
mkdir -m 700 "$out"
python3 "$r/source/packaging/build.py" deb --binary "$b/agent-target/release/yofc-management-agent" --sha256 86308aec6b414b2c9dd7c6a845985e24f3c8bfba17deb018047c9ad90d764f37 --architecture arm64 --version "0.1.0~r77.1.$(cut -c1-7 "$r/evidence/agent.rev")-1" --destination "$out/agent" --source-manifest "$r/source/source-manifest.json" --bridge-bundle "$b/artifacts/agent-native-r37/root/usr/share/kura-management-agent/java/org.eclipse.kura.management.bridge.jar" --bridge-sha256 daaa8964ea2b77fe3c88d2291c0ca7c37631add743780828ea15cc8b633de867 --core-loader-sha256 547a54ef690cb38f4895bfd659883c32a0003addb53bd633a236daffc706b033 --runtime-profile legacy-root-v1 > "$out/agent.json"
old=.management-restart-20261201/legacy-bundle-r76/artifacts/agent.deb
new=$(ls "$out"/agent/*.deb)
dpkg --compare-versions "$(dpkg-deb -f "$new" Version)" gt "$(dpkg-deb -f "$old" Version)"
dpkg -i "$old"
systemctl is-active kura-management-agent
etc=/etc/kura-management-agent
dpkg-deb -x "$old" "$out/previous"
systemctl stop kura-management-agent
dpkg -i "$new"
cmp "$r/source/packaging/setup.py" /usr/lib/kura-management-agent/setup.py
test -z "$(dpkg --audit)"
/usr/sbin/kura-agent-setup check
test ! -e "$etc/local-enrollment-before.env"
test ! -e "$etc/.identity-installing"
# Recreate the pre-marker historical boundary in this new Root.
install -m0600 "$etc/agent.env" "$etc/local-enrollment-before.env"
sha256sum "$etc/agent.env" "$etc/local-enrollment-before.env" > "$out/before.sha256"
python3 -I "$out/previous/usr/lib/kura-management-agent/setup.py" check
if /usr/sbin/kura-agent-setup check; then exit 1; else echo "current_check_rc=$?"; fi
if systemctl start kura-management-agent; then exit 1; else echo "systemd_start_rc=$?"; fi
systemctl show kura-management-agent -p MainPID -p ExecStartPre -p Result
test "$(systemctl show -p MainPID --value kura-management-agent)" = 0
journalctl -b -u kura-management-agent -n 15 --no-pager | grep -F 'Interrupted identity installation: preserve the original local backup'
systemctl stop kura-management-agent
sha256sum -c "$out/before.sha256"
sha256sum "$old" "$new"

#!/usr/bin/env bash
set -euo pipefail
base="$PWD/.management-restart-20261201/candidate-r85"
vm="${1:?VM}"
test "$vm" = yofc-candidate-r85-gw-1
test "$(cat "$base/evidence/gateway-deps.exit")" = 0
id=$(awk '/^ID:/{print $2}' "$base/evidence/gateway-id.txt")
test "$(orbctl info "$id" | awk '/^Name:/{print $2}')" = "$vm"
check="$base/evidence/guest-root.txt"
if [ ! -e "$check" ]; then
    orbctl run -m "$id" -u root -w / sh -ec 'stat -c %d:%i /; sha256sum /etc/machine-id | cut -d" " -f1; cat /proc/sys/kernel/random/boot_id; cat /etc/debian_version' > "$check"
fi
expected_root=$(sed -n '1p' "$check")
expected_machine=$(sed -n '2p' "$check")
expected_boot=$(sed -n '3p' "$check")
orb_root=(orbctl run -m "$id" -u root -w /)
"${orb_root[@]}" /bin/bash -s -- "$expected_root" "$expected_machine" "$expected_boot" <<'GUEST'
set -euo pipefail
test "$(stat -c %d:%i /)" = "$1"
test "$(sha256sum /etc/machine-id | cut -d' ' -f1)" = "$2"
test "$(cat /proc/sys/kernel/random/boot_id)" = "$3"
test ! -e /srv/yofc-r85
test ! -e /opt/eclipse/kura
install -d -m 700 /srv/yofc-r85
GUEST
COPYFILE_DISABLE=1 tar -cf - -C "$base/verification/deploy" . -C "$base/evidence" seven-candidate.sha256 key-addon-installed.sha256 | "${orb_root[@]}" /bin/tar -xf - -C /srv/yofc-r85
expected_loader=$(shasum -a 256 "$base/verification/gen_config_ini.sh" | awk '{print $1}')
expected_bridge=$(shasum -a 256 "$base/verification/bridge.jar" | awk '{print $1}')
expected_api=$(shasum -a 256 "$base/maven/org/eclipse/kura/org.eclipse.kura.api/3.0.0-SNAPSHOT/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar" | awk '{print $1}')
expected_agent=$(shasum -a 256 "$base/agent-target/release/yofc-management-agent" | awk '{print $1}')
expected_manifest=$(shasum -a 256 "$base/verification/deploy-core-manifest.json" | awk '{print $1}')
"${orb_root[@]}" /bin/bash -s -- "$expected_root" "$expected_machine" "$expected_boot" "$expected_loader" "$expected_bridge" "$expected_api" "$expected_agent" "$expected_manifest" <<'GUEST'
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
umask 077
test "$(stat -c %d:%i /)" = "$1"
test "$(sha256sum /etc/machine-id | cut -d' ' -f1)" = "$2"
test "$(cat /proc/sys/kernel/random/boot_id)" = "$3"
cd /srv/yofc-r85
sha256sum --strict -c seven-candidate.sha256
apt-get install -y ./kura-management-agent.deb
test "$(dpkg-query -W -f '${db:Status-Status}' kura-management-agent)" = installed
if dpkg-query -W -f '${db:Status-Status}' kura-core 2>/dev/null | grep -Fx installed; then exit 22; fi
apt-get install -y ./kura-core.deb
apt-get install -y ./kura-networking.deb ./kura-management-ui.deb ./kura-deployment.deb ./kura-wires.deb ./kura-cloud.deb
test -z "$(dpkg --audit)"
sha256sum --strict -c key-addon-installed.sha256
dpkg-query -W -f '${Package}\t${Version}\t${db:Status-Status}\n' kura-core kura-management-agent kura-networking kura-management-ui kura-deployment kura-wires kura-cloud
printf '%s  %s\n' "$4" /opt/eclipse/kura/bin/gen_config_ini.sh "$5" /usr/share/kura-management-agent/java/org.eclipse.kura.management.bridge.jar "$6" /opt/eclipse/kura/plugins/3s/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar "$6" /opt/eclipse/kura/libexec/key-recovery/lib/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar "$7" /usr/bin/yofc-management-agent "$8" /opt/eclipse/kura/libexec/key-backup/manifest.json | sha256sum --strict -c -
apt-get install -y --no-install-recommends curl
curl --cacert /etc/kura/recovery-tls/server.crt --fail --silent --show-error --retry 8 --retry-connrefused --max-time 5 -o /dev/null -w 'recovery HTTPS %{http_code}\n' https://localhost:9443/
setup=/usr/lib/kura-management-agent/runtime_setup.py
systemctl stop kura.service kura-management-agent-v2.service
for name in init peer reader switch; do cat /proc/sys/kernel/random/uuid > "$name.id"; done
python3 -B "$setup" initialize --request-id "$(cat init.id)"
systemctl stop kura.service kura-management-agent-v2.service
python3 -B "$setup" authorize-kura-peer --request-id "$(cat peer.id)"
python3 -B "$setup" authorize-enrollment-reader --request-id "$(cat reader.id)"
python3 -B "$setup" authorize-kura-remote-switch --request-id "$(cat switch.id)" --initialization-id "$(cat init.id)"
systemctl enable --now kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket
systemctl start kura-management-agent-v2.service kura.service
for attempt in $(seq 1 45); do
  p=$(systemctl show -p MainPID --value kura.service)
  if test "$p" != 0 && test "$(basename "$(readlink /proc/"$p"/exe 2>/dev/null || true)")" = java &&
      test "$(readlink /proc/"$p"/fd/9 2>/dev/null || true)" = /run/kura-key-service/writers/lease.lock; then
    break
  fi
  sleep 1
done
for service in NetworkManager.service kura-management-agent-v2.service kura.service; do
  systemctl is-active "$service"
  systemctl show -p MainPID "$service"
done
p=$(systemctl show -p MainPID --value kura.service)
a=$(systemctl show -p MainPID --value kura-management-agent-v2.service)
test "$(basename "$(readlink /proc/"$p"/exe)")" = java
test "$(readlink /proc/"$p"/fd/9)" = /run/kura-key-service/writers/lease.lock
test "$(awk '/^CapEff:/{print $2}' /proc/"$a"/status)" = 0000000000000000
test "$(awk '/^NoNewPrivs:/{print $2}' /proc/"$a"/status)" = 1
for proc in "$p" "$a"; do awk '/^Uid:|^NoNewPrivs:|^CapEff:/' "/proc/$proc/status"; done
java -version
GUEST

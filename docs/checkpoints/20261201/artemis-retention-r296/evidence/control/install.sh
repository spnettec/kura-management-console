set -euo pipefail
umask 077
export DEBIAN_FRONTEND=noninteractive
cd /srv/yofc-r296
test "$(hostname)" = yofc-artemis-retention-r296-20261205
test "$(stat -c '%d:%i' /)" = "$(cat root)"
sha256sum --strict --status -c packages.sha256
for p in agent core networking gwt deployment wires artemis mosquitto-clients libmosquitto1; do dpkg-deb -f "$p.deb" Package Version Architecture; done
test "$(cat /proc/sys/kernel/random/boot_id)" = "$(cat boot-before)"
apt-get install -y -qq ./libmosquitto1.deb ./mosquitto-clients.deb
apt-get install -y -qq ./agent.deb
test "$(dpkg-query -W -f='${db:Status-Status}' kura-management-agent)" = installed
apt-get install -y -qq ./core.deb
apt-get install -y -qq ./networking.deb ./gwt.deb ./deployment.deb ./wires.deb ./artemis.deb
test -z "$(dpkg --audit)"
dpkg-query -W -f='${Package}\t${Version}\t${db:Status-Status}\n' kura-core kura-management-agent kura-networking kura-management-ui kura-deployment kura-wires kura-artemis mosquitto-clients
java -version 2>&1 | head -1
install -d -m 700 material && dpkg-deb -x artemis.deb material/artemis-archive
python3 - <<'PY'
from pathlib import Path
import hashlib
prefix=Path('material/artemis-archive'); jars=sorted(prefix.rglob('*.jar')); assert len(jars)>=7
for artifact in jars:
    installed=Path('/')/artifact.relative_to(prefix)
    assert hashlib.sha256(installed.read_bytes()).hexdigest()==hashlib.sha256(artifact.read_bytes()).hexdigest(), installed
    print('PAYLOAD', hashlib.sha256(installed.read_bytes()).hexdigest(), installed)
PY
curl --cacert /etc/kura/recovery-tls/server.crt --fail --silent --show-error --retry 7 --retry-connrefused --max-time 6 -o /dev/null -w 'recovery HTTPS %{http_code}\n' https://localhost:9443/
systemctl stop kura.service kura-management-agent-v2.service
python3 /usr/lib/kura-management-agent/runtime_setup.py initialize --request-id "$(cat /proc/sys/kernel/random/uuid)"
systemctl enable kura-management-agent-v2.service >/dev/null 2>&1
systemctl start kura-management-agent-v2.service kura.service
for unit in NetworkManager.service kura-management-agent-v2.service kura.service; do systemctl is-active "$unit"; done
printf '%s\n' "$(cat root)" "$(sha256sum /etc/machine-id | cut -d' ' -f1)" "$(cat /proc/sys/kernel/random/boot_id)" > material/identity.txt; chmod 0600 material/identity.txt
echo install-done

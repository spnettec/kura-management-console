#!/bin/bash
# R365 guest, part B: dpkg --configure resumes the killed Core installation, then the installer's remaining steps
# (the four addon packages, the payload comparison, the two authorizations, the Agent enablement and the Kura start).
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
cd /srv/yofc-r365
test "$(hostname)" = yofc-core-install-interrupt-r365-20261207
marker=$1; count=$2
say() { printf '%s  %s\n' "$(date '+%H:%M:%S')" "$*"; }
uuid() { cat /proc/sys/kernel/random/uuid; }
SETUP=/usr/lib/kura-management-agent/runtime_setup.py
printf 'Dir::Etc::sourcelist "/dev/null";\nDir::Etc::sourceparts "/srv/yofc-r365/empty-sources";\n' > offline-apt.conf
export APT_CONFIG="$PWD/offline-apt.conf" FILES=http://127.0.0.1:18188
systemctl is-active --quiet r365-packages || systemd-run --unit=r365-packages-2 --working-directory="$PWD" -- python3 -m http.server 18188 --bind 127.0.0.1 --directory /srv/yofc-r365 >/dev/null
sha() { sha256sum "$1.deb" | cut -d' ' -f1; }
export AGENT_SHA=$(sha agent) CORE_SHA=$(sha core)
export ADDON_SHAS="$(sha networking),$(sha gwt),$(sha deployment),$(sha wires)"
IFS=, read -r -a addon_hashes <<< "$ADDON_SHAS"
packages=(kura-management-agent kura-core kura-networking kura-management-ui kura-deployment kura-wires)

say "[resume] dpkg --configure kura-core"
rc=0; dpkg --configure kura-core > "$PWD/configure.dpkg" 2>&1 || rc=$?
cut -c1-200 "$PWD/configure.dpkg" | tail -12; printf 'dpkg-configure-core=%s\n' "$rc"; test "$rc" = 0
test "$(dpkg-query -W -f='${db:Status-Status} ${Version}' kura-core)" = "installed $(dpkg-deb -f /tmp/e2e/debs/kura-core.deb Version)"
test -z "$(dpkg --audit)"; test ! -e /var/lib/kura-key-service/maintenance.json
log=$(cat "$PWD/installer-log-path"); n=$(wc -l < "$PWD/installer-log-at-the-kill")
echo "--- the installer log, phase lines written after the kill:"
tail -n +"$((n + 1))" "$log" | grep "^INSTALLER\|^PREPARED\|^READY\|^CONFIGURED\|Finished" | cut -c1-120
test -e /lib/systemd/system/kura.service; echo "kura.service: unit-file=$(systemctl show -p UnitFileState --value kura.service)"
echo "Kura right after the configure, before any start command: $(systemctl is-active kura || true)"
printf 'PACKAGE-PAIR core=%s agent=%s\n' "$CORE_SHA" "$AGENT_SHA"

say "[3/5 rest] install the four addon packages"
for package in kura-networking kura-management-ui kura-deployment kura-wires; do
    deb="/tmp/e2e/debs/$package.deb"
    apt-get install -y -qq "$deb"
    [ "$(dpkg-query -W -f='${db:Status-Status}' "$package")" = installed ]
    [ "$(dpkg-query -W -f='${Version}' "$package")" = "$(dpkg-deb -f "$deb" Version)" ]
done
dpkg-query -W -f='${Package} ${db:Status-Status} ${Version}\n' "${packages[@]}"
    # apt may already have this Debian version. Compare the executable payload to these exact archives.
    python3 - "${packages[@]}" <<'PAYLOAD'
import hashlib
from pathlib import Path
import subprocess
import sys
import tarfile

for package in sys.argv[1:]:
    deb = Path("/tmp/e2e/debs") / (package + ".deb")
    owned = set(subprocess.check_output(["dpkg-query", "-L", package], text=True).splitlines())
    count = 0
    with subprocess.Popen(["dpkg-deb", "--fsys-tarfile", deb], stdout=subprocess.PIPE) as proc:
        with tarfile.open(fileobj=proc.stdout, mode="r|") as archive:
            for entry in archive:
                path = "/" + entry.name.removeprefix("./")
                if not entry.isfile() or not (path.endswith(".jar") or path in (
                        "/usr/bin/yofc-management-agent", "/usr/lib/kura-management-agent/runtime_setup.py")):
                    continue
                if path not in owned or Path(path).is_symlink():
                    sys.exit(f"{package} installed payload ownership/type mismatch: {path}")
                with open(path, "rb") as actual, archive.extractfile(entry) as expected:
                    if hashlib.file_digest(actual, "sha256").digest() != hashlib.file_digest(expected, "sha256").digest():
                        sys.exit(f"{package} installed payload differs: {path}")
                count += 1
        proc.stdout.read()
        if proc.wait() or count == 0:
            sys.exit(f"{package} payload verification failed")
    print(f"PACKAGE-PAYLOAD {package} verified={count}")
PAYLOAD

    printf 'PACKAGE-SET %s %s %s\n' "$CORE_SHA" "$AGENT_SHA" "${addon_hashes[*]}"

say "      verify native recovery TLS before starting Core"
recovery_status=$(curl --fail --silent --show-error --retry 8 --retry-connrefused --max-time 3 \
    --noproxy '*' --cacert /etc/kura/recovery-tls/server.crt -o /dev/null -w '%{http_code}' https://localhost:9443/)
[ "$recovery_status" = 200 ]
systemctl is-active --quiet kura-key-recovery.service

say "[4/5] initialize, stop units, authorize-kura-peer, authorize-enrollment-reader"
# 初始化与授权期间将两个服务置于停止状态。
systemctl stop kura.service kura-management-agent-v2.service 2>/dev/null || true
initialization_id=$(uuid)
python3 "$SETUP" initialize --request-id "$initialization_id"
systemctl stop kura.service kura-management-agent-v2.service 2>/dev/null || true
python3 "$SETUP" authorize-kura-peer --request-id "$(uuid)"
python3 "$SETUP" authorize-enrollment-reader --request-id "$(uuid)"

python3 "$SETUP" authorize-kura-remote-switch --request-id "$(uuid)" --initialization-id "$initialization_id"
systemctl enable --now kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket

say "[5/5] enable the local agent at boot and start Kura"
systemctl enable --now kura-management-agent-v2.service
systemctl start kura.service
sleep 3
systemctl is-active kura-management-agent-v2.service
systemctl is-active kura.service
say "== install done =="

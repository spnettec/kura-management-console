#!/bin/bash
# R365 guest, part B (second version): the first version ran dpkg --configure successfully and then stopped on a
# path of mine (/tmp is a tmpfs in this container, so the downloaded debs were gone after the cold boot). The debs
# are taken from /srv/yofc-r365 now. If Core is already installed the configure step is not repeated.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
cd /srv/yofc-r365
test "$(hostname)" = yofc-core-install-interrupt-r365-20261207
say() { printf '%s  %s\n' "$(date '+%H:%M:%S')" "$*"; }
uuid() { cat /proc/sys/kernel/random/uuid; }
SETUP=/usr/lib/kura-management-agent/runtime_setup.py
printf 'Dir::Etc::sourcelist "/dev/null";\nDir::Etc::sourceparts "/srv/yofc-r365/empty-sources";\n' > offline-apt.conf
export APT_CONFIG="$PWD/offline-apt.conf"
role_of() { case "$1" in kura-management-agent) echo agent;; kura-core) echo core;; kura-networking) echo networking;; kura-management-ui) echo gwt;; kura-deployment) echo deployment;; kura-wires) echo wires;; esac; }
sha() { sha256sum "$1.deb" | cut -d' ' -f1; }
export AGENT_SHA=$(sha agent) CORE_SHA=$(sha core)
export ADDON_SHAS="$(sha networking),$(sha gwt),$(sha deployment),$(sha wires)"
IFS=, read -r -a addon_hashes <<< "$ADDON_SHAS"
packages=(kura-management-agent kura-core kura-networking kura-management-ui kura-deployment kura-wires)

say "[resume] dpkg --configure kura-core"
if test "$(dpkg-query -W -f='${db:Status-Status}' kura-core)" = installed; then
    echo "kura-core is already installed: the first attempt of this part ran the configure successfully (install-b.log) and stopped afterwards on a path of mine"
else
    rc=0; dpkg --configure kura-core > "$PWD/configure.dpkg" 2>&1 || rc=$?
    cut -c1-200 "$PWD/configure.dpkg" | tail -12; printf 'dpkg-configure-core=%s\n' "$rc"; test "$rc" = 0
fi
test "$(dpkg-query -W -f='${db:Status-Status} ${Version}' kura-core)" = "installed $(dpkg-deb -f /srv/yofc-r365/core.deb Version)"
test -z "$(dpkg --audit)"; test ! -e /var/lib/kura-key-service/maintenance.json && echo "fence: absent"
log=$(cat "$PWD/installer-log-path")
echo "--- the installer log at the kill ends with: $(tail -1 "$log" | cut -c1-80)"
echo "--- installer logs written by the resume (the postinst names its log after the minute it starts):"
for f in $(find /var/log -name 'kura_core_install_*.log' -newer "$PWD/installer-log-at-the-kill" | sort); do echo "== $f"; grep "^INSTALLER\|^PREPARED\|^READY\|^CONFIGURED\|Finished\|installed to" "$f" | cut -c1-120 || true; done
test "$(find /var/log -name 'kura_core_install_*.log' -newer "$PWD/installer-log-at-the-kill" | xargs grep -l "^READY install" | wc -l)" -ge 1
echo "the resume reached READY"
test -e /lib/systemd/system/kura.service; echo "kura.service: unit-file=$(systemctl show -p UnitFileState --value kura.service)"
echo "Kura before the installer's last step: $(systemctl is-active kura || true)"
echo "key service: $(systemctl is-active kura-key-service.socket kura-key-recovery.service 2>&1 | paste -sd' ')"

say "[3/5 rest] install the four addon packages"
for package in kura-networking kura-management-ui kura-deployment kura-wires; do
    deb="/srv/yofc-r365/$(role_of "$package").deb"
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

ROLE = {"kura-management-agent": "agent", "kura-core": "core", "kura-networking": "networking", "kura-management-ui": "gwt", "kura-deployment": "deployment", "kura-wires": "wires"}
for package in sys.argv[1:]:
    deb = Path("/srv/yofc-r365") / (ROLE[package] + ".deb")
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

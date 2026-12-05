#!/bin/bash
# 在网关内以 root 执行：安装依赖与已选网关发行包，初始化 agent，完成两项本地授权，启动两个服务。
# 由宿主的 04-gateway-install.sh 经 gw_run 送入；变量由包装脚本提供：
#   FILES      宿主 httpd 地址      CORE_SHA / AGENT_SHA  Core 与 Agent 的 SHA-256；ADDON_SHAS 为可选的四组件摘要（逗号分隔）
#   TTY        可选，把步骤摘要同步显示到该终端（用于虚拟机控制台截图）
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
say() { printf '%s  %s\n' "$(date '+%H:%M:%S')" "$*" | { if [ -n "${TTY:-}" ]; then tee -a "$TTY"; else cat; fi; } || true; }
tty_setup() {
    [ -n "${TTY:-}" ] || return 0
    local unit="getty@${TTY#/dev/}" i              # chvt 要终端号（tty3 → 3），systemd 的单元名要 tty3
    chvt "${TTY#/dev/tty}" || true
    # 切到一个还没有 getty 的终端时，systemd 会自动在上面起一个（autovt）：它启动时会对终端做
    # vhangup，登录横幅也会盖掉此刻写上去的内容。等它起来、横幅打完，再清屏。
    for i in $(seq 1 50); do systemctl is-active -q "$unit" 2>/dev/null && break; sleep 0.2; done
    sleep 1
    setterm -term linux -blank 0 < "$TTY" > "$TTY" 2>/dev/null || true
    printf '\033[2J\033[H' > "$TTY" || true
}
SETUP=/usr/lib/kura-management-agent/runtime_setup.py
uuid() { cat /proc/sys/kernel/random/uuid; }

tty_setup
say "== YOFC Kura gateway: install =="

say "[1/5] apt dependencies"
apt-get update -qq
apt-get install -y -qq python3 libssl3 gpsd openjdk-21-jre-headless dnsmasq-base isc-dhcp-client bind9-utils
say "      java $(java -version 2>&1 | head -1 | cut -d'"' -f2)"

say "[2/5] download debs, verify sha256"
install -d -m 0700 /tmp/e2e/debs
packages=(kura-management-agent kura-core)
hashes=("$AGENT_SHA" "$CORE_SHA")
urls=("${AGENT_URL:-$FILES/kura-management-agent.deb}" "${CORE_URL:-$FILES/kura-core.deb}")
if [ -n "${ADDON_SHAS:-}" ]; then
    [[ "$ADDON_SHAS" =~ ^[a-f0-9]{64}(,[a-f0-9]{64}){3}$ ]]
    IFS=, read -r -a addon_hashes <<< "$ADDON_SHAS"
    packages+=(kura-networking kura-management-ui kura-deployment kura-wires)
    hashes+=("${addon_hashes[@]}")
    for sha in "${addon_hashes[@]}"; do urls+=("$FILES/packages/$sha.deb"); done
fi
for i in "${!packages[@]}"; do
    deb="/tmp/e2e/debs/${packages[i]}.deb"
    curl -fsS -m 900 -o "$deb" "${urls[i]}"
    printf '%s  %s\n' "${hashes[i]}" "$deb" | sha256sum --strict -c -
    actual=$(dpkg-deb -f "$deb" Package)
    if [ "$actual" != "${packages[i]}" ]; then
        echo "Expected ${packages[i]} at ${urls[i]}, received $actual" >&2
        exit 1
    fi
done

say "[3/5] install selected gateway packages"
for package in "${packages[@]}"; do
    deb="/tmp/e2e/debs/$package.deb"
    apt-get install -y -qq "$deb"
    [ "$(dpkg-query -W -f='${db:Status-Status}' "$package")" = installed ]
    [ "$(dpkg-query -W -f='${Version}' "$package")" = "$(dpkg-deb -f "$deb" Version)" ]
done
dpkg-query -W -f='${Package} ${db:Status-Status} ${Version}\n' "${packages[@]}"
if [ -n "${ADDON_SHAS:-}" ]; then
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
fi
printf 'PACKAGE-PAIR core=%s agent=%s\n' "$CORE_SHA" "$AGENT_SHA"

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
printf '%s\n' "$initialization_id" > /srv/yofc-r297/initialization.id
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

set -euo pipefail
cd /srv/yofc-r292
test "$(hostname)" = yofc-nm-handback-r292-20261205
test ! -e /opt/eclipse/kura
test ! -e /var/lib/kura-management-nm-writer
export FILES=http://127.0.0.1:18189
systemctl stop r292-packages.service 2>/dev/null || true
systemd-run --unit=r292-packages --working-directory="$PWD" -- python3 -m http.server 18189 --bind 127.0.0.1 --directory /srv/yofc-r292
sha() { sha256sum "$1.deb" | cut -d' ' -f1; }
export AGENT_SHA=$(sha agent) CORE_SHA=$(sha core)
export CORE_URL="$FILES/packages/$CORE_SHA.deb" AGENT_URL="$FILES/packages/$AGENT_SHA.deb"
export ADDON_SHAS="$(sha networking),$(sha gwt),$(sha deployment),$(sha wires)"
bash vm-install.sh
test -s /srv/yofc-r292/initialization.id
observer=$(dpkg-deb -f observer.deb Version); test "$observer" = "$(dpkg-query -W -f="${Version}" kura-management-agent)"; dpkg -i observer.deb
systemctl is-active kura-management-agent-v2 kura NetworkManager
dpkg-query -W -f="${Package} ${Version}\n" kura-core kura-networking kura-management-agent kura-management-nm-observer

set -euo pipefail
cd /srv/yofc-r309
test "$(hostname)" = yofc-nm-replay-r309-20261206
test ! -e /opt/eclipse/kura
test ! -e /var/lib/kura-management-nm-writer
export FILES=http://127.0.0.1:18189
systemctl stop r297-packages.service 2>/dev/null || true
systemd-run --unit=r297-packages --working-directory="$PWD" -- python3 -m http.server 18189 --bind 127.0.0.1 --directory /srv/yofc-r309
sha() { sha256sum "$1.deb" | cut -d' ' -f1; }
export AGENT_SHA=$(sha agent) CORE_SHA=$(sha core)
export CORE_URL="$FILES/packages/$CORE_SHA.deb" AGENT_URL="$FILES/packages/$AGENT_SHA.deb"
export ADDON_SHAS="$(sha networking),$(sha gwt),$(sha deployment),$(sha wires)"
bash vm-install.sh
test -s /srv/yofc-r309/initialization.id
observer=$(dpkg-deb -f observer.deb Version); test "$observer" = "$(dpkg-query -W -f="${Version}" kura-management-agent)"; dpkg -i observer.deb
systemctl is-active kura-management-agent-v2 kura NetworkManager
dpkg-query -W -f="${Package} ${Version}\n" kura-core kura-networking kura-management-agent kura-management-nm-observer

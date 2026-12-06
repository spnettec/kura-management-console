set -euo pipefail
cd /srv/yofc-r364
test "$(hostname)" = yofc-sibling-upgrade-interrupt-r364-20261207
test "$(findmnt -n -o PROPAGATION /run)" = shared
test ! -e /opt/eclipse/kura
dpkg -i deps-ssh.deb deps-nft.deb
printf 'Dir::Etc::sourcelist "/dev/null";\nDir::Etc::sourceparts "/srv/yofc-r364/empty-sources";\n' > offline-apt.conf
export APT_CONFIG="$PWD/offline-apt.conf" FILES=http://127.0.0.1:18188
systemd-run --unit=r364-packages --working-directory="$PWD" -- python3 -m http.server 18188 --bind 127.0.0.1 --directory /srv/yofc-r364
sha() { sha256sum "$1.deb" | cut -d' ' -f1; }
export AGENT_SHA=$(sha agent) CORE_SHA=$(sha core)
export CORE_URL="$FILES/packages/$CORE_SHA.deb" AGENT_URL="$FILES/packages/$AGENT_SHA.deb"
export ADDON_SHAS="$(sha networking),$(sha gwt),$(sha deployment),$(sha wires)"
bash vm-install.sh

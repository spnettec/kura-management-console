set -euo pipefail
cd /srv/yofc-r158
test "$(hostname)" = yofc-main-cold-r158-20261203
test "$(findmnt -n -o PROPAGATION /run)" = shared
test ! -e /opt/eclipse/kura
dpkg --compare-versions "$(dpkg-deb -f wires.deb Version)" gt "$(dpkg-deb -f wires-before.deb Version)"
dpkg -i deps-ssh.deb deps-nft.deb
printf 'Dir::Etc::sourcelist "/dev/null";\nDir::Etc::sourceparts "/srv/yofc-r158/empty-sources";\n' > offline-apt.conf
export APT_CONFIG="$PWD/offline-apt.conf" FILES=http://127.0.0.1:18158
systemd-run --unit=r158-packages --working-directory="$PWD" -- python3 -m http.server 18158 --bind 127.0.0.1 --directory "$PWD"
sha() { sha256sum "$1.deb" | cut -d' ' -f1; }
export AGENT_SHA=$(sha agent) CORE_SHA=$(sha core)
export CORE_URL="$FILES/packages/$CORE_SHA.deb" AGENT_URL="$FILES/packages/$AGENT_SHA.deb"
export ADDON_SHAS="$(sha networking),$(sha gwt),$(sha deployment),$(sha wires-before)"
bash vm-install.sh

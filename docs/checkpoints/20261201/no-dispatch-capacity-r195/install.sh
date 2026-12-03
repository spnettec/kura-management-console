set -euo pipefail
cd /srv/yofc-r195
test "$(hostname)" = yofc-no-dispatch-capacity-r195-20261203
test "$(findmnt -n -o PROPAGATION /run)" = shared
test ! -e /opt/eclipse/kura
dpkg -i deps-ssh.deb deps-nft.deb
printf 'Dir::Etc::sourcelist "/dev/null";\nDir::Etc::sourceparts "/srv/yofc-r195/empty-sources";\n' > offline-apt.conf
export APT_CONFIG="$PWD/offline-apt.conf" FILES=http://127.0.0.1:18188
systemd-run --unit=r195-packages --working-directory="$PWD" -- python3 -m http.server 18188 --bind 127.0.0.1 --directory /srv/yofc-r195
sha() { sha256sum "$1.deb" | cut -d' ' -f1; }
export AGENT_SHA=$(sha agent) CORE_SHA=$(sha core)
export CORE_URL="$FILES/packages/$CORE_SHA.deb" AGENT_URL="$FILES/packages/$AGENT_SHA.deb"
export ADDON_SHAS="$(sha networking),$(sha gwt),$(sha deployment),$(sha wires)"
bash vm-install.sh

apt-get install -q -y "$PWD/cloud.deb"
dpkg-query -W -f='${Package} ${db:Status-Status} ${Version}\n' kura-cloud
test -z "$(dpkg --audit)"

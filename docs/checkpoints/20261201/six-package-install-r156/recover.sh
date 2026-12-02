#!/bin/bash
set -euo pipefail
cd /srv/yofc-r156
test "$(hostname)" = yofc-six-package-install-r156-20261203
pkg="$PWD/packages/$1.deb"
test "$(sha256sum "$pkg" | cut -d ' ' -f1)" = "$1"
export APT_CONFIG="$PWD/offline-apt.conf" DEBIAN_FRONTEND=noninteractive
apt-get install -y --reinstall "$pkg"
test -z "$(dpkg --audit)"
# Recheck the same payload comparison used by the released installer.
sed -n '/^    python3 - "\${packages\[@\]}" <<.PAYLOAD./,/^PAYLOAD$/{/python3 - "/d;/^PAYLOAD$/d;p;}' vm-install.sh > verify-restored.py
test -s verify-restored.py
python3 verify-restored.py kura-management-agent kura-core kura-networking kura-management-ui kura-deployment kura-wires
sha256sum --strict -c snapshot.sha256

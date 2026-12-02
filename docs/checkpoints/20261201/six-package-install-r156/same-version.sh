#!/bin/bash
set -eu -o pipefail
test "$(hostname)" = yofc-six-package-install-r156-20261203
cd /srv/yofc-r156
test "$(systemctl show -p MainPID --value kura.service)" = 0
test -z "$(dpkg --audit)"
pkg="/srv/yofc-r156/packages/$1.deb"
rel=$(dpkg-deb --fsys-tarfile "$pkg" | tar -tf - | grep -E '^\./opt/eclipse/kura/siblings/wires/4s/org\.eclipse\.kura\.wire\.script\.tools-[^/]+\.jar$')
test "$(dpkg-query -W -f='${Version}' kura-wires)" = "$(dpkg-deb -f "$pkg" Version)"
# Model a same-version rebuild using only the prior signed-off test component.
sha256sum /opt/eclipse/kura/user/snapshots/snapshot_0.xml > snapshot.sha256
dpkg-deb --raw-extract "$pkg" same-version-input
dpkg-deb --fsys-tarfile historical-wires.deb | tar -xOf - "$rel" > "same-version-input/$rel"
sha256sum "same-version-input/$rel" "/${rel#./}"
if cmp -s "same-version-input/$rel" "/${rel#./}"; then exit 1; fi
if [ -f same-version-input/DEBIAN/md5sums ]; then
    (cd same-version-input && md5sum "${rel#./}") > alternate.md5
    awk -v path="${rel#./}" '$2 != path' same-version-input/DEBIAN/md5sums >> alternate.md5
    mv alternate.md5 same-version-input/DEBIAN/md5sums
fi
dpkg-deb --build --root-owner-group same-version-input variant.deb
dpkg -i variant.deb
sha256sum "same-version-input/$rel" "/${rel#./}"
cmp "same-version-input/$rel" "/${rel#./}"
dpkg-query -W -f='${db:Status-Status} ${Version}\n' kura-wires

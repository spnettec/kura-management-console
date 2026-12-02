#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-r017-r123-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = "$1"
cd /srv/yofc-r123
sha256sum -c maintenance-installer.sha256
dpkg-deb -f maintenance-installer.deb Package Version Architecture Depends
package=$(dpkg-deb -f maintenance-installer.deb Package)
status=$(dpkg-query -W -f '${db:Status-Status}' "$package" 2>/dev/null || true)
test "$status" != installed
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends ./maintenance-installer.deb
test -z "$(dpkg --audit)"
test -z "$(dpkg --verify "$package")"
sha256sum /usr/lib/kura-management-console/installer.py

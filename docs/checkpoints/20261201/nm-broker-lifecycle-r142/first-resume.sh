#!/bin/bash
set -euo pipefail
umask 077
cd /srv/r142
install -d -m700 /etc/kura-management-nm-observer
test ! -e /etc/kura-management-nm-observer/config.json
dpkg-deb --fsys-tarfile ./observer.deb | tar -xOf - ./usr/share/doc/kura-management-nm-observer/config.json.example > /etc/kura-management-nm-observer/config.json
python3 -B probe.py disabled
systemctl enable --now kura-management-nm-observer.socket kura-management-nm-writer.socket kura-management-nm-firewall-boot.service
python3 -B probe.py enabled
# A world-readable probe in volatile storage lets systemd's ordinary nobody account run it.
install -m644 probe.py /tmp/r142-probe.py
runuser -u nobody -- python3 -B /tmp/r142-probe.py unprivileged
dpkg --remove kura-management-nm-observer
python3 -B probe.py removed
dpkg --unpack ./observer.deb
test "$(dpkg-query -W -f '${db:Status-Abbrev}' kura-management-nm-observer)" = 'iU '
echo 'dpkg unpacked; stopping before configure'

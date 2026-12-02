#!/bin/bash
set -euo pipefail
test "$(hostname)" = yofc-nm-remove-r144b-current
cd /srv
test ! -e r144-stop-locks.tsv
hook=/run/systemd/system/kura-management-nm-observer.socket.d
test ! -e "$hook"
mkdir "$hook"
cat > "$hook/90-r144-observe.conf" <<'UNIT'
[Socket]
ExecStopPost=/usr/bin/python3 -I -B /srv/check-held.py
UNIT
systemctl daemon-reload
systemctl enable --now kura-management-nm-observer.socket kura-management-nm-writer.socket kura-management-nm-firewall-boot.service
systemctl is-active --quiet kura-management-nm-observer.socket
dpkg --remove kura-management-nm-observer
cat r144-stop-locks.tsv
test "$(grep -c 'busy$' r144-stop-locks.tsv)" = 3
rm "$hook/90-r144-observe.conf"
rmdir "$hook"
dpkg -i observer.deb
systemctl enable --now kura-management-nm-observer.socket kura-management-nm-writer.socket kura-management-nm-firewall-boot.service
systemctl is-active kura-management-nm-observer.socket kura-management-nm-writer.socket
test -z "$(dpkg --audit)"

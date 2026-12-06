#!/bin/bash
# Ordinary-mode scene: release set + diagnostic Agent, LAN/WAN configured, observer + writer root provisioned,
# no takeover fences. The takeover review must pass here before the settle-window reproduction.
set -euo pipefail
umask 077
S=$(cd "$(dirname "$0")/.." && pwd); C="$S/control"; id=$(cat "$S/evidence/id")
R(){ l=$1; shift; test -e "$S/evidence/$l.log" && mv "$S/evidence/$l.log" "$S/evidence/stale-$l-$(date +%s).log"; python3 - "$S" "$l" <<'PY'
import sys
from pathlib import Path
p=Path(sys.argv[1])/'evidence/exit-codes.tsv'
if p.exists():
    rows=[l for l in p.read_text().splitlines() if not l.startswith(sys.argv[2]+'\t')]; p.write_text('\n'.join(rows)+'\n')
PY
bash "$C/record.sh" "$l" "$@"; }
for f in lan-fixture.sh commissioning-probe.py installed.py await-model.sh main.sh session.sh baseline-request.json review-only.py relink-boot.sh; do orbctl run -m "$id" -u root sh -ec "cat > /srv/yofc-r334/$f" < "$C/$f"; done
for step in "$@"; do case "$step" in
companion) R companion-install orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r334; for attempt in $(seq 1 30); do if dpkg -i observer.deb > observer-install.log 2>&1; then break; fi; sleep 2; done; tail -2 observer-install.log; dpkg -s kura-management-nm-observer | grep -q "Status: install ok installed"; python3 -B installed.py > installed.tsv; grep ^TOTALS installed.tsv'
orbctl run -m "$id" -u root bash -c 'cd /srv/yofc-r334; rm -f root machine.sha256 boot.id' ;;
lan) R lan-fixture orbctl run -m "$id" -u root bash /srv/yofc-r334/lan-fixture.sh ;;
resolver) R stock-resolver orbctl run -m "$id" -u root bash -ec 'systemctl mask --runtime --now dnsmasq.service 2>&1 | tail -1; test "$(systemctl show -P MainPID dnsmasq.service)" = 0'
R upstream orbctl run -m "$id" -u root bash -ec 'systemd-run --unit=r297-upstream /usr/sbin/ip netns exec r297-wan /usr/sbin/dnsmasq --keep-in-foreground --no-resolv --no-hosts --bind-interfaces --listen-address=198.51.100.2 --address=/r297.test/203.0.113.235 --address=/r297.test/2001:db8:ffff::235 --log-queries --log-facility=-; systemctl is-active r297-upstream' ;;
configure) R configure-lan orbctl run -m "$id" -u root bash -c 'cd /srv/yofc-r334; bash session.sh before baseline-request.json'
R device-types-settled orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r334; for name in y289lan4 y289vlan y289wan y289edit; do for attempt in $(seq 1 60); do nmcli -g GENERAL.DBUS-PATH device show "$name" >/dev/null 2>&1 && break; sleep 1; done; path=$(nmcli -g GENERAL.DBUS-PATH device show "$name"); test "$(busctl --system get-property org.freedesktop.NetworkManager "$path" org.freedesktop.NetworkManager.Device DeviceType)" = "u 11"; done; nmcli -g GENERAL.CON-UUID device show y289vlan > vlan.uuid; cat vlan.uuid'
R baseline-active orbctl run -m "$id" -u root bash /srv/yofc-r334/await-model.sh original ;;
pre) orbctl run -m "$id" -u root sh -ec 'cat > /srv/yofc-r334/commission-pre.sh' < "$C/commission-pre.sh"
R commission-pre orbctl run -m "$id" -u root bash /srv/yofc-r334/commission-pre.sh ;;
review) R review-before orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r334; python3 review-only.py'; cut -c1-300 "$S/evidence/review-before.log" ;;
*) echo "unknown step $step"; exit 2;; esac; done

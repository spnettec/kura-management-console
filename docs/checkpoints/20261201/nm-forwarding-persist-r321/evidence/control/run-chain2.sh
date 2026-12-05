#!/bin/bash
# Fresh OrbStack VM through commission with the diagnostic agent; one label per step.
set -euo pipefail
S=$(cd "$(dirname "$0")/.." && pwd); id=$(cat "$S/evidence/id")
R(){ l=$1; shift; test -e "$S/evidence/$l.log" && mv "$S/evidence/$l.log" "$S/evidence/stale-$l-$(date +%s).log"; python3 - "$S" "$l" <<'PY'
import sys
from pathlib import Path
p=Path(sys.argv[1])/'evidence/exit-codes.tsv'
if p.exists():
    rows=[l for l in p.read_text().splitlines() if not l.startswith(sys.argv[2]+'\t')]; p.write_text('\n'.join(rows)+'\n')
PY
bash "$S/control/record.sh" "$l" "$@"; }




for f in lan-fixture.sh commissioning.sh commissioning-probe.py native-fence-probe.py native-startup-probe.py installed.py lan-history.py await-model.sh main.sh session.sh service-packets.sh dns-client.py baseline-request.json review-once.py; do orbctl run -m "$id" -u root sh -ec "cat > /srv/yofc-r321b/$f" < "$S/control/$f"; done
R companion-install orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r321b; test "$(dpkg-deb -f observer.deb Version)" = "$(dpkg-query -W -f="\${Version}" kura-management-agent)"; for attempt in $(seq 1 30); do if dpkg -i observer.deb > observer-install.log 2>&1; then break; fi; sleep 2; done; tail -2 observer-install.log; test "$(dpkg-query -W -f="\${db:Status-Status}" kura-management-nm-observer)" = installed; python3 -B installed.py > installed.tsv; grep ^TOTALS installed.tsv; systemctl show kura-dhcp.service -p Id -p NoNewPrivileges -p DropInPaths'
orbctl run -m "$id" -u root bash -c 'cd /srv/yofc-r321b; rm -f root machine.sha256 boot.id'
R lan-fixture orbctl run -m "$id" -u root bash /srv/yofc-r321b/lan-fixture.sh
R stock-resolver orbctl run -m "$id" -u root bash -ec 'systemctl mask --runtime --now dnsmasq.service 2>&1 | tail -1; test "$(systemctl show -P MainPID dnsmasq.service)" = 0'
R upstream orbctl run -m "$id" -u root bash -ec 'systemd-run --unit=r297-upstream /usr/sbin/ip netns exec r297-wan /usr/sbin/dnsmasq --keep-in-foreground --no-resolv --no-hosts --bind-interfaces --listen-address=198.51.100.2 --address=/r297.test/203.0.113.235 --address=/r297.test/2001:db8:ffff::235 --log-queries --log-facility=-; systemctl is-active r297-upstream'
R configure-lan orbctl run -m "$id" -u root bash -c 'cd /srv/yofc-r321b; bash session.sh before baseline-request.json'
R device-types-settled orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r321b; for name in y289lan4 y289vlan y289wan y289edit; do for attempt in $(seq 1 60); do nmcli -g GENERAL.DBUS-PATH device show "$name" >/dev/null 2>&1 && break; sleep 1; done; path=$(nmcli -g GENERAL.DBUS-PATH device show "$name"); test "$(busctl --system get-property org.freedesktop.NetworkManager "$path" org.freedesktop.NetworkManager.Device DeviceType)" = "u 11"; done; nmcli -g GENERAL.CON-UUID device show y289vlan > vlan.uuid; cat vlan.uuid'
R baseline-active orbctl run -m "$id" -u root bash /srv/yofc-r321b/await-model.sh original
R baseline-history orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r321b; python3 -B lan-history.py'
R commission orbctl run -m "$id" -u root bash /srv/yofc-r321b/commissioning.sh
R review-detail orbctl run -m "$id" -u root bash -ec 'journalctl -b --no-pager | grep -E "handover (request|review) refused" | tail -5'

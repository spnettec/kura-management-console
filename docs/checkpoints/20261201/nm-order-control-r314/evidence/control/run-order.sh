#!/bin/bash
# gw-* order: lan-fixture -> configure-lan -> await-model -> baseline-history -> observer + writer root -> review
set -euo pipefail
S=$(cd "$(dirname "$0")/.." && pwd); C="$S/control"; id=$(cat "$S/evidence/id")
R(){ l=$1; shift; if test -e "$S/evidence/$l.log"; then mv "$S/evidence/$l.log" "$S/evidence/stale-$l-$(date +%s).log"; fi; bash "$C/record.sh" "$l" "$@"; }
for f in lan-fixture.sh commissioning.sh commissioning-probe.py native-fence-probe.py native-startup-probe.py installed.py lan-history.py await-model.sh main.sh session.sh service-packets.sh dns-client.py baseline-request.json review-once.py review-only.py; do orbctl run -m "$id" -u root sh -ec "cat > /srv/yofc-r314/$f" < "$C/$f"; done
grep -v 'native-fence-probe' "$C/commissioning.sh" > /tmp/r314-commission-pre.sh; orbctl run -m "$id" -u root sh -ec 'cat > /srv/yofc-r314/commission-pre.sh' < /tmp/r314-commission-pre.sh
R lan-fixture orbctl run -m "$id" -u root bash /srv/yofc-r314/lan-fixture.sh
R stock-resolver orbctl run -m "$id" -u root bash -ec 'systemctl mask --runtime --now dnsmasq.service 2>&1 | tail -1; test "$(systemctl show -P MainPID dnsmasq.service)" = 0'
R upstream orbctl run -m "$id" -u root bash -ec 'systemd-run --unit=r297-upstream /usr/sbin/ip netns exec r297-wan /usr/sbin/dnsmasq --keep-in-foreground --no-resolv --no-hosts --bind-interfaces --listen-address=198.51.100.2 --address=/r297.test/203.0.113.235 --address=/r297.test/2001:db8:ffff::235 --log-queries --log-facility=- 2>&1 | tail -1; sleep 1; systemctl is-active r297-upstream'
R configure-lan orbctl run -m "$id" -u root bash -c 'cd /srv/yofc-r314; bash session.sh before baseline-request.json'
R baseline-active orbctl run -m "$id" -u root bash /srv/yofc-r314/await-model.sh original
sleep 6; R baseline-history orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r314; python3 -B lan-history.py' || { sleep 6; R baseline-history orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r314; python3 -B lan-history.py'; }
echo "== network configured; now observer + writer root (gw-* order)"
R companion-install orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r314; dpkg -i observer.deb 2>&1 | tail -1; python3 -B installed.py > installed.tsv; grep ^TOTALS installed.tsv'
R commission-pre orbctl run -m "$id" -u root bash /srv/yofc-r314/commission-pre.sh
R review-order orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r314; python3 review-only.py'

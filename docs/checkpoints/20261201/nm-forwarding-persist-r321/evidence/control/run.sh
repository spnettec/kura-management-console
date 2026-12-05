#!/bin/bash
# R297 VM: fresh OrbStack guest with the owned-services Networking fix -> takeover -> owned cold boot -> DHCP/DNS packets.
set -euo pipefail
umask 077
S=$(cd "$(dirname "$0")/.." && pwd); C="$S/control"
R(){ l=$1; shift; if test -e "$S/evidence/$l.log"; then mv "$S/evidence/$l.log" "$S/evidence/stale-$l-$(date +%s).log"; fi
python3 - "$S" "$l" <<'PY'
import sys
from pathlib import Path
p=Path(sys.argv[1])/'evidence/exit-codes.tsv'
if p.exists():
    rows=[l for l in p.read_text().splitlines() if not l.startswith(sys.argv[2]+'\t')]; p.write_text('\n'.join(rows)+('\n' if rows else ''))
PY
bash "$C/record.sh" "$l" "$@"; }
id=$(cat "$S/evidence/id" 2>/dev/null || true)
for step in "$@"; do
case "$step" in
create) test -z "$id" || { echo already-created; exit 3; }; bash "$C/create.sh"; id=$(cat "$S/evidence/id") ;;
stage) R stage python3 "$C/stage.py" "$S" ;;
install) for f in install.sh vm-install.sh; do orbctl run -m "$id" -u root sh -ec "cat > /srv/yofc-r321b/$f" < "$C/$f"; done
    R install orbctl run -m "$id" -u root bash /srv/yofc-r321b/install.sh || true
    grep -q "== install done ==" "$S/evidence/install.log" ;;
chain) bash "$C/run-chain2.sh" ;;
chain2) R baseline-history orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r321b; python3 -B lan-history.py'
    R commission orbctl run -m "$id" -u root bash /srv/yofc-r321b/commissioning.sh
    R review-detail orbctl run -m "$id" -u root bash -ec 'journalctl -b --no-pager | grep -E "handover (request|review) refused" | tail -5' ;;
handover) R handover orbctl run -m "$id" -u root bash -ec 'umask 077; cd /srv/yofc-r321b; grep -o "profile-[0-9a-f-]*" /etc/kura-startup/nm-owner.jvm.args > source-profile.id; cat source-profile.id; python3 -B native-startup-probe.py' ;;
approved) R approved-owner orbctl run -m "$id" -u root bash -ec 'systemctl is-active kura kura-management-agent-v2 NetworkManager kura-dhcp named; cd /srv/yofc-r321b && bash main.sh; stat -c "Root %d:%i" /' ;;
pre-cold) R park-kura orbctl run -m "$id" -u root bash -ec 'systemctl stop kura; test "$(systemctl show -P MainPID kura)" = 0; echo stopped'
    R prepare-cold orbctl run -m "$id" -u root bash /srv/yofc-r321b/prepare-cold.sh
    grep -q "enabled enabled enabled enabled" "$S/evidence/prepare-cold.log" ;;
unprepared) orbctl stop "$id"; printf 'reboot-stop\t0\n' >> "$S/evidence/exit-codes.tsv"; orbctl start "$id" >/dev/null
    for i in $(seq 1 60); do orbctl run -m "$id" -u root sh -ec 'systemctl is-active --quiet kura-management-agent-v2.service' 2>/dev/null && break; sleep 3; done; sleep 25
    printf '%s\n' "$(orbctl run -m "$id" -u root cat /proc/sys/kernel/random/boot_id)" > "$S/evidence/boot-unprepared.id"; cat "$S/evidence/boot-unprepared.id"
    R unprepared-observe orbctl run -m "$id" -u root bash /srv/yofc-r321b/cold-observe.sh || true ;;
v6frag) R v6frag-owned orbctl run -m "$id" -u root bash -ec 'for i in $(seq 1 40); do a=$(systemctl is-active kura-dhcp named | paste -sd,); test "$a" = active,active && break; sleep 2; done; echo "services $(systemctl is-active kura kura-dhcp named | paste -sd,)"; cd /srv/yofc-r321b; python3 v6frag-owned.py run p1; nft list table ip6 nat | grep -c masquerade; echo "startup refused total: $(journalctl -b --no-pager | grep -c "startup refused")  REBOUND: $(journalctl -b --no-pager | grep -c REBOUND)"' ;;
reboot) orbctl stop "$id"; printf 'reboot-stop\t0\n' >> "$S/evidence/exit-codes.tsv"; orbctl start "$id" >/dev/null
    for i in $(seq 1 90); do orbctl run -m "$id" -u root sh -ec 'systemctl is-active --quiet kura.service' 2>/dev/null && break; sleep 3; done; sleep 20
    R boot-id orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r321b; cat boot.id > boot-takeover.id; cat /proc/sys/kernel/random/boot_id > boot.id; cat boot.id' ;;
relink) R relink orbctl run -m "$id" -u root bash /srv/yofc-r321b/relink-boot.sh ;;
observe) R cold-observe orbctl run -m "$id" -u root bash /srv/yofc-r321b/cold-observe.sh ;;
services) for f in resolver-fixture.sh; do orbctl run -m "$id" -u root sh -ec "cat > /srv/yofc-r321b/$f" < "$C/$f"; done
    R resolver-fixture orbctl run -m "$id" -u root bash /srv/yofc-r321b/resolver-fixture.sh
    sleep 40
    for f in dhcp-client.sh; do orbctl run -m "$id" -u root sh -ec "cat > /srv/yofc-r321b/$f; chmod 0755 /srv/yofc-r321b/$f" < "$C/$f"; done
    R owned-services-state orbctl run -m "$id" -u root bash -ec 'systemctl show kura-dhcp named kura kura-management-agent-v2 -p Id -p ActiveState -p MainPID | paste -sd" " | sed "s/Id=/\nId=/g"; ss -H -ltnp "( sport = :53 )" | awk "{print \$4}" | sort -u | paste -sd" "; grep -v "^\s*//" /etc/bind/named.conf.options | grep -A3 forwarders | head -5; grep -c . /etc/bind/named.conf.options; grep -E "^dhcp-(option|range)" /proc/$(systemctl show -p MainPID --value kura-dhcp)/root/run/kura-dhcp-config.conf 2>/dev/null; grep -i "services only\|DHCP/DNS" /var/log/kura.log | tail -3 | cut -c1-200'
    R service-packets orbctl run -m "$id" -u root bash /srv/yofc-r321b/service-packets.sh owned 11 ;;
park) R final-state orbctl run -m "$id" -u root bash /srv/yofc-r321b/final-state.sh; orbctl stop "$id"; printf 'park\t0\n' >> "$S/evidence/exit-codes.tsv" ;;
*) echo "unknown step $step"; exit 2;;
esac; done

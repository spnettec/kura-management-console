#!/bin/bash
# R292 phase B: the owned gateway across a real Linux boot (prepare -> reboot -> relink -> observe), one step per argument.
set -euo pipefail
S=$(cd "$(dirname "$0")/.." && pwd); id=$(cat "$S/evidence/id")
R(){ l=$1; shift; if test -e "$S/evidence/$l.log"; then mv "$S/evidence/$l.log" "$S/evidence/stale-$l-$(date +%s).log"; fi
python3 - "$S" "$l" <<'PY'
import sys
from pathlib import Path
p=Path(sys.argv[1])/'evidence/exit-codes.tsv'
if p.exists():
    rows=[l for l in p.read_text().splitlines() if not l.startswith(sys.argv[2]+'\t')]; p.write_text('\n'.join(rows)+('\n' if rows else ''))
PY
bash "$S/control/record.sh" "$l" "$@"; }
push() { for f in "$@"; do orbctl run -m "$id" -u root sh -ec "cat > /srv/yofc-r292/$f" < "$S/control/$f"; done; }
for step in "$@"; do
case "$step" in
push) push prepare-cold.sh cold-observe.sh relink-boot.sh confirmed-edit.py stage-confirmed-candidate.py stopped-nat.py publish-original.py release-plan.py release-apply.py ordinary-after-release.sh commissioning-probe.py
        orbctl run -m "$id" -u root bash -ec 'umask 077; cd /srv/yofc-r292; mkdir -p r230 release; test -d r230 && test -d release && echo workdirs' ;;
park-kura) R park-kura orbctl run -m "$id" -u root bash -ec 'systemctl stop kura; test "$(systemctl show -P MainPID kura)" = 0; echo stopped' ;;
prepare-cold) R prepare-cold orbctl run -m "$id" -u root bash /srv/yofc-r292/prepare-cold.sh ;;
reboot-unprepared) orbctl stop "$id"; printf 'unprepared-stop\t%s\n' $? >> "$S/evidence/exit-codes.tsv"; orbctl start "$id" >/dev/null; printf 'unprepared-start\t%s\n' $? >> "$S/evidence/exit-codes.tsv"
        for i in $(seq 1 60); do orbctl run -m "$id" -u root sh -ec 'systemctl is-active --quiet kura-management-agent-v2.service' 2>/dev/null && break; sleep 3; done; sleep 25
        R unprepared-boot orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r292; echo "unprepared boot $(cat /proc/sys/kernel/random/boot_id) takeover boot $(cat boot.id)"; systemctl show kura.service kura-management-nm-firewall-boot.service -p Id -p ActiveState -p MainPID | paste -sd" "; journalctl -b --no-pager | grep -c "startup refused"; journalctl -b --no-pager | grep "Core native NM startup refused" | head -2 | cut -c1-300' ;;
reboot-owned) orbctl stop "$id"; printf 'stop\t%s\n' $? >> "$S/evidence/exit-codes.tsv"; orbctl start "$id" >/dev/null; printf 'start\t%s\n' $? >> "$S/evidence/exit-codes.tsv"
        for i in $(seq 1 60); do orbctl run -m "$id" -u root sh -ec 'systemctl is-active --quiet kura-management-nm-firewall-boot.service && systemctl is-active --quiet kura-management-agent-v2.service' 2>/dev/null && break; sleep 3; done
        sleep 20; R boot-owned-id orbctl run -m "$id" -u root bash -ec 'cat /proc/sys/kernel/random/boot_id | tee /srv/yofc-r292/boot-owned.id; test "$(cat /srv/yofc-r292/boot-owned.id)" != "$(cat /srv/yofc-r292/boot.id)"' ;;
relink) R relink orbctl run -m "$id" -u root bash /srv/yofc-r292/relink-boot.sh
        R boot-id orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r292; cat boot.id > boot-takeover.id; cat /proc/sys/kernel/random/boot_id > boot.id; cat boot.id' ;;
observe) R cold-observe orbctl run -m "$id" -u root bash /srv/yofc-r292/cold-observe.sh ;;
edit) R confirmed-edit orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r292; python3 -B confirmed-edit.py' ;;
stop-main) R original-main-stop orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r292; cmp boot.id /proc/sys/kernel/random/boot_id && echo same-boot; systemctl stop kura; test "$(systemctl show -P MainPID kura)" = 0; ls /opt/eclipse/kura/user/snapshots | wc -l' ;;
candidate) R original-candidate orbctl run -m "$id" -u root bash -ec 'umask 077; cd /srv/yofc-r292; python3 -B stage-confirmed-candidate.py' ;;
stop-main-2) R original-main-stop-2 orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r292; cmp boot.id /proc/sys/kernel/random/boot_id && echo same-boot; systemctl stop kura; test "$(systemctl show -P MainPID kura)" = 0; ls /opt/eclipse/kura/user/snapshots | wc -l' ;;
restart-nat) R kura-restart-nat orbctl run -m "$id" -u root bash -ec 'systemctl restart kura; sleep 5; for i in $(seq 1 45); do c=$(curl -k -s -o /dev/null -w "%{http_code}" --max-time 2 https://127.0.0.1/ || true); test "$c" = 200 -o "$c" = 302 && break; sleep 2; done; echo "https=$c"; systemctl show -P MainPID kura.service; echo "dhcp=$(systemctl show -P MainPID kura-dhcp.service) refused=$(journalctl -b --no-pager | grep -c "DHCP configuration refused" || true)"; nft list tables | grep -c yofc_nm' ;;
stopped-nat) R original-stop-nat orbctl run -m "$id" -u root bash -ec 'umask 077; cd /srv/yofc-r292/r230; python3 -B ../stopped-nat.py' ;;
publish) R original-publish orbctl run -m "$id" -u root bash -ec 'umask 077; cd /srv/yofc-r292/r230; python3 -B ../publish-original.py' ;;
release-plan) R release-plan orbctl run -m "$id" -u root bash -ec 'umask 077; cd /srv/yofc-r292/release; python3 -B ../release-plan.py' ;;
release-apply) R release-apply orbctl run -m "$id" -u root bash -ec 'umask 077; cd /srv/yofc-r292/release; python3 -B ../release-apply.py' ;;
reboot-release) orbctl stop "$id"; printf 'release-stop\t%s\n' $? >> "$S/evidence/exit-codes.tsv"; orbctl start "$id" >/dev/null; printf 'release-start\t%s\n' $? >> "$S/evidence/exit-codes.tsv"
        for i in $(seq 1 60); do orbctl run -m "$id" -u root sh -ec 'systemctl is-active --quiet kura.service' 2>/dev/null && break; sleep 3; done; sleep 15
        R release-boot-id orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r292; cat boot.id > boot-handback.id; cat /proc/sys/kernel/random/boot_id > boot.id; cat boot.id; systemctl show kura.service -p ActiveState -p MainPID -p Result' ;;
gate) R release-gate orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r292; setpriv --regid=kura-management --clear-groups --bounding-set=-all --inh-caps=-all --ambient-caps=-all --no-new-privs /usr/bin/yofc-management-agent native-nm-firewall-boot check-core | tee release/boot-proof.json; python3 -B -c "import json; from pathlib import Path; v=json.loads(Path(\"release/boot-proof.json\").read_bytes()); assert v[\"state\"]==\"HANDBACK_RELEASED\" and v[\"bootId\"]==Path(\"/proc/sys/kernel/random/boot_id\").read_text().strip(), v"; printf "refused=%s\n" "$(journalctl -b --no-pager | grep -c "startup refused")"; systemctl show kura.service kura-management-nm-firewall-boot.service -p Id -p ActiveState -p MainPID | paste -sd" "' ;;
ordinary) R relink-release orbctl run -m "$id" -u root bash /srv/yofc-r292/relink-boot.sh
        R ordinary-after-release orbctl run -m "$id" -u root bash /srv/yofc-r292/ordinary-after-release.sh ;;
*) echo "unknown step $step"; exit 2;;
esac; done

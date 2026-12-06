#!/bin/bash
# R345: missing / ghost / empty / external / contradictory configuration in the newest snapshot, each followed by a real boot,
# on a Kura without the Agent.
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
id=$(cat "$S/evidence/id" 2>/dev/null || true); T=/srv/yofc-r345
push(){ for f in "$@"; do orbctl run -m "$id" -u root sh -ec "cat > $T/$f" < "$C/$f"; done; }
reboot(){ orbctl stop "$id"; printf 'reboot-stop\t0\n' >> "$S/evidence/exit-codes.tsv"; orbctl start "$id" >/dev/null
    for i in $(seq 1 90); do orbctl run -m "$id" -u root sh -ec 'systemctl is-active --quiet kura.service' 2>/dev/null && break; sleep 3; done; sleep 40
    R "$1-boot" orbctl run -m "$id" -u root bash -ec "cd $T; python3 -B partial.py state $1-boot"
    R "$1-relink" orbctl run -m "$id" -u root bash -ec "cd $T; cat /proc/sys/kernel/random/boot_id > boot.id; bash relink-boot.sh" || true
    sleep 20; R "$1-after-relink" orbctl run -m "$id" -u root bash "$T/after.sh" "$1-after-relink"; }
for step in "$@"; do
case "$step" in
create) test -z "$id" || { echo already-created; exit 3; }; bash "$C/create.sh"; id=$(cat "$S/evidence/id") ;;
stage) R stage python3 "$C/stage.py" "$S" ;;
standalone) push standalone.sh lan-fixture.sh await-model.sh session.sh baseline-request.json resolver-fixture.sh relink-boot.sh partial.py after.sh
    R standalone-install orbctl run -m "$id" -u root bash "$T/standalone.sh"
    orbctl run -m "$id" -u root bash -c "cd $T; rm -f root machine.sha256"
    R lan-fixture orbctl run -m "$id" -u root bash -ec "cd $T; sed -i 's/^systemctl start kura\$/systemctl start kura || true/' lan-fixture.sh; bash lan-fixture.sh"
    R stock-resolver orbctl run -m "$id" -u root bash -ec 'systemctl mask --runtime --now dnsmasq.service 2>&1 | tail -1; true'
    R configure-lan orbctl run -m "$id" -u root bash -c "cd $T; bash session.sh before baseline-request.json"
    R baseline-active orbctl run -m "$id" -u root bash "$T/await-model.sh" original
    sleep 6; R baseline orbctl run -m "$id" -u root bash -ec "cd $T; python3 -B partial.py take; python3 -B partial.py ocd" ;;
missing) R missing-write orbctl run -m "$id" -u root bash -ec "cd $T; python3 -B partial.py missing"; reboot missing ;;
ghost) R ghost-write orbctl run -m "$id" -u root bash -ec "cd $T; python3 -B partial.py ghost"; reboot ghost ;;
factory) R factory-write orbctl run -m "$id" -u root bash -ec "cd $T; python3 -B partial.py factory-missing"; reboot factory ;;
fwempty) R fwempty-write orbctl run -m "$id" -u root bash -ec "cd $T; python3 -B partial.py firewall-empty"; reboot fwempty ;;
external) R external-write orbctl run -m "$id" -u root bash -ec "cd $T; python3 -B partial.py external"; reboot external ;;
factorywrong) R factorywrong-write orbctl run -m "$id" -u root bash -ec "cd $T; python3 -B partial.py factory-wrong"; reboot factorywrong ;;
final) R final-state orbctl run -m "$id" -u root bash -ec 'dpkg-query -W -f="\${Package} \${db:Status-Status} \${Version}\n" kura-core kura-networking; dpkg-query -W -f="\${Package} \${Version}\n" kura-management-agent 2>&1 | head -1 || true; echo "audit rows: $(dpkg --audit | grep -c . || true)"' ;;
*) echo "unknown step $step"; exit 2;;
esac; done

#!/bin/bash
# R292 phase A2: the remaining commission and handover steps after the baseline listener model settled.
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
R baseline-history orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r292; python3 -B lan-history.py'
R commission orbctl run -m "$id" -u root bash /srv/yofc-r292/commissioning.sh
R review-detail orbctl run -m "$id" -u root bash -ec 'journalctl -b --no-pager | grep -E "handover (request|review) refused" | tail -5'
R handover orbctl run -m "$id" -u root bash -ec 'umask 077; cd /srv/yofc-r292; cat operation.id source-profile.id; python3 -B native-startup-probe.py'
R approved-owner orbctl run -m "$id" -u root bash -ec 'systemctl is-active kura kura-management-agent-v2 NetworkManager kura-dhcp named; main.sh; stat -c "Root %d:%i" /'

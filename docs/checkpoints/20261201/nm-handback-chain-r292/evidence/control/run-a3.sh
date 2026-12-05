#!/bin/bash
# R292 phase A3: the native startup handover (seal -> COMMITTED) with a private installation request.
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
R handover orbctl run -m "$id" -u root bash -ec 'umask 077; cd /srv/yofc-r292; python3 -B native-startup-probe.py'
R approved-owner orbctl run -m "$id" -u root bash -ec 'systemctl is-active kura kura-management-agent-v2 NetworkManager kura-dhcp named; cd /srv/yofc-r292 && bash main.sh; stat -c "Root %d:%i" /'

#!/bin/bash
# R292 phase A: fresh OrbStack guest through install, commission and the native NM takeover (COMMITTED); one label per step.
set -euo pipefail
S=$(cd "$(dirname "$0")/.." && pwd)
R(){ l=$1; shift; if test -e "$S/evidence/$l.log"; then mv "$S/evidence/$l.log" "$S/evidence/stale-$l-$(date +%s).log"; fi
python3 - "$S" "$l" <<'PY'
import sys
from pathlib import Path
p=Path(sys.argv[1])/'evidence/exit-codes.tsv'
if p.exists():
    rows=[l for l in p.read_text().splitlines() if not l.startswith(sys.argv[2]+'\t')]; p.write_text('\n'.join(rows)+('\n' if rows else ''))
PY
bash "$S/control/record.sh" "$l" "$@"; }
phase=${1:-all}
if [[ $phase == all || $phase == create ]]; then
  test ! -e "$S/evidence/id" || { echo "already created"; exit 3; }
  bash "$S/control/create.sh"
fi
id=$(cat "$S/evidence/id")
if [[ $phase == all || $phase == install ]]; then
  R stage python3 "$S/control/stage.py" "$S"
  for f in install.sh vm-install.sh; do orbctl run -m "$id" -u root sh -ec "cat > /srv/yofc-r292/$f" < "$S/control/$f"; done
  R install orbctl run -m "$id" -u root bash /srv/yofc-r292/install.sh
fi
if [[ $phase == all || $phase == commission ]]; then
  bash "$S/control/run-chain2.sh"
  R handover orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r292; source=$(grep -o "profile-[0-9a-f-]*" startup-original.raw | head -1); printf "%s\n" "$source" > source-profile.id; cat operation.id; cat source-profile.id; python3 -B native-startup-probe.py'
  R approved-owner orbctl run -m "$id" -u root bash -ec 'systemctl is-active kura kura-management-agent-v2 NetworkManager kura-dhcp named; main.sh; stat -c "Root %d:%i" /'
fi

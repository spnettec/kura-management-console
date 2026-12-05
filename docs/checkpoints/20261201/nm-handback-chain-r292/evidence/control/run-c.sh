#!/bin/bash
# R292 phase C: owner archive and re-takeover after the released handback (R234 sequence), one step per argument.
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
for step in "$@"; do
case "$step" in
push) orbctl run -m "$id" -u root bash -ec 'umask 077; mkdir -p /srv/yofc-r292/r234; echo workdir'
      for f in "$S"/control/retakeover/*.py "$S"/control/commissioning-probe.py; do orbctl run -m "$id" -u root sh -ec "cat > /srv/yofc-r292/r234/$(basename $f)" < "$f"; done
;;
prepare) R retakeover-prepare orbctl run -m "$id" -u root bash -ec 'umask 077; cd /srv/yofc-r292/r234; grep -o "profile-[0-9a-f-]*" /etc/kura-startup/nm-owner.jvm.args > source-profile.id; cat source-profile.id; cat /etc/kura-startup/nm-owner.jvm.args | tr " " "\n" | grep -c "management.ordinary"; sha256sum /etc/kura-startup/nm-owner.jvm.args /etc/kura-startup/nm-native-ownership-profile.json /etc/kura/.*nm-released-* /opt/eclipse/kura/framework/.*nm-released-* /opt/eclipse/kura/user/snapshots/snapshot_*.xml $(cd /var/lib/kura-management-nm-writer && find firewall nm-template nm-ownership nm/nat-confirmed.json -type f | sort | sed "s#^#/var/lib/kura-management-nm-writer/#") > retained-before.sha256; wc -l retained-before.sha256; systemctl show -P MainPID kura.service' ;;
archive) R retakeover-archive orbctl run -m "$id" -u root bash -ec 'umask 077; cd /srv/yofc-r292/r234; python3 -B archive.py' ;;
fresh-plan) R retakeover-fresh-plan orbctl run -m "$id" -u root bash -ec 'umask 077; cd /srv/yofc-r292/r234; python3 -B fresh-plan.py' ;;
fence) R retakeover-fence orbctl run -m "$id" -u root bash -ec 'umask 077; cd /srv/yofc-r292/r234; python3 -B new-native-fence.py' ;;
startup) R retakeover-startup orbctl run -m "$id" -u root bash -ec 'umask 077; cd /srv/yofc-r292/r234; python3 -B new-native-startup.py' ;;
final) R retakeover-final orbctl run -m "$id" -u root bash -ec 'umask 077; cd /srv/yofc-r292/r234; python3 -B final.py' ;;
*) echo "unknown step $step"; exit 2;;
esac; done

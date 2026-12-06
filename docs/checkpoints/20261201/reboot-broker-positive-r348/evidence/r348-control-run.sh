#!/bin/bash
# R348 steps. Each step: one log, one exit-code row; a repeated step renames its old log to stale-*.
set -euo pipefail
umask 077
S=$(cd "$(dirname "$0")/.." && pwd); C="$S/control"
R(){ l=$1; shift; if test -e "$S/evidence/$l.log"; then mv "$S/evidence/$l.log" "$S/evidence/stale-$l-$(date +%s).log"; fi
python3 - "$S" "$l" <<'PY'
import sys
from pathlib import Path
p=Path(sys.argv[1])/'evidence/exit-codes.tsv'
if p.exists(): p.write_text(''.join(x+'\n' for x in p.read_text().splitlines() if not x.startswith(sys.argv[2]+'\t')))
PY
local -a cmd=(); for a in "$@"; do if test "$a" = g; then cmd+=(orbctl run -m "$id" -u root); else cmd+=("$a"); fi; done
bash "$C/record.sh" "$l" "${cmd[@]}"; }
id=$(cat "$S/evidence/id" 2>/dev/null || true); T=/srv/yofc-r348
g(){ orbctl run -m "$id" -u root "$@"; }
push(){ for f in "$@"; do orbctl push -m "$id" "$C/$f" "$f" >/dev/null; g sh -ec "install -m 700 -o root -g root /home/heyoulin/$f $T/$f"; done; }
for step in "$@"; do case "$step" in
create) test -z "$id" || { echo already-created; exit 3; }; bash "$C/create.sh"; id=$(cat "$S/evidence/id") ;;
stage) R stage python3 "$C/stage.py" "$S" ;;
standalone) push standalone.sh session.sh request.py guard.sh state.sh
  R standalone-install g bash "$T/standalone.sh"
  g bash -ec "cd $T; rm -f root machine.sha256; install -m 700 -o root -g root guard.sh /usr/local/sbin/r348-guard.sh" ;;
baseline) g bash -ec 'cd /srv/yofc-r348; test ! -e root; stat -c "%d:%i" / > root; sha256sum /etc/machine-id > machine.sha256; echo "identity re-recorded for the installed system"' 
  g sh -c 'cat /proc/sys/kernel/random/boot_id' > "$S/evidence/boot-before.txt"
  R baseline g bash -ec "cd $T; bash state.sh baseline; bash session.sh before" ;;
arm) push guest-arm.sh guard.sh.install; R arm g bash "$T/guest-arm.sh" ;;
wait) b=; for i in $(seq 1 150); do sleep 5; b=$(g sh -c 'cat /proc/sys/kernel/random/boot_id' 2>/dev/null || true); test -n "$b" && test "$b" != "$(cat "$S/evidence/boot-before.txt")" && break; done
  echo "boot-after=$b" | tee "$S/evidence/boot-after.txt"; for i in $(seq 1 60); do g sh -ec 'systemctl is-active --quiet kura.service' 2>/dev/null && break; sleep 3; done; sleep 25
  R after-reboot g bash "$T/state.sh after-reboot" ;;
disarm) push guest-disarm.sh; R disarm g bash "$T/guest-disarm.sh" ;;
final) R final-state g bash -ec 'dpkg-query -W -f="\${Package} \${db:Status-Status} \${Version}\n" kura-core kura-networking; dpkg-query -W -f="\${Package} \${Version}\n" kura-management-agent 2>&1 | head -1; echo "audit rows: $(dpkg --audit | grep -c . || true)"; systemctl is-active kura.service; ls /opt/eclipse/kura/user/snapshots | grep -c "snapshot_.*xml$"' ;;
*) echo "unknown step $step"; exit 2;;
esac; done

#!/bin/bash
# Boot-time guard: while the flag exists, the pre-experiment snapshot becomes the newest one before Kura starts,
# so that the watchdog cannot have been re-armed from a snapshot written during the experiment.
set -euo pipefail
flag=/srv/yofc-r348/guard.flag; snapdir=/opt/eclipse/kura/user/snapshots
test -e "$flag" || exit 0
src=$(cat "$flag"); test -f "$src"
dst="$snapdir/snapshot_$(date +%s%3N).xml"
install -o kurad -g kurad -m 0600 "$src" "$dst"
echo "guard: copied $(basename "$src") -> $(basename "$dst")"

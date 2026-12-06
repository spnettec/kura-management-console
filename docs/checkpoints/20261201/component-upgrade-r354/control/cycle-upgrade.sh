#!/bin/bash
# Host driver: stage the successor, record the baseline, upgrade in place, check the legal Main.
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); e="$r/evidence"; d=(docker --context orbstack); id=$(cat "$e/id")
pkg=$1; name=$2; role=$3
record() { "$r/control/record.sh" "$@"; }
test "$("${d[@]}" inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'r353-component-purge-interrupt []'
"${d[@]}" cp "$r/artifacts/$pkg-r354.deb" "$id:/srv/yofc-r353/$role-r354.deb"
"${d[@]}" cp "$r/control/upgrade-guest.sh" "$id:/srv/yofc-r353/upgrade-guest.sh"
record "$name-stage" "${d[@]}" exec "$id" bash -ec 'cd /srv/yofc-r353; printf "%s  %s\n" "'$(cat "$e/build-$pkg-sha256")'" "'"$role"-r354.deb'" | sha256sum --status -c -; printf "%s  %s\n" "'$(cat "$e/build-$pkg-sha256")'" "/srv/yofc-r353/'"$role"'-r354.deb" > "'"$role"'-r354.sha256"; echo staged'
P=("${d[@]}" exec "$id" bash /srv/yofc-r353/upgrade-guest.sh "$pkg" "$name")
record "$name-baseline" "${P[@]}" baseline "$role"
record "$name-upgrade" "${P[@]}" upgrade "$role"
for attempt in $(seq 1 60); do "${d[@]}" exec "$id" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
record "$name-upgraded-main" "${d[@]}" exec "$id" bash /srv/yofc-r353/main.sh

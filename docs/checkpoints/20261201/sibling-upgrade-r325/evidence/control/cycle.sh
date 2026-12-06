#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); e="$r/evidence"; d=(docker --context orbstack); id=$(cat "$e/id")
pkg=$1; name=$2
record() { "$r/control/record.sh" "$@"; }
if test "$3" = stage; then
    "${d[@]}" cp "$r/artifacts/$pkg-r325.deb" "$id:/srv/yofc-r323/$name-r325.deb"
    "${d[@]}" cp "$r/control/upgrade-guest.sh" "$id:/srv/yofc-r323/upgrade-guest.sh"
    record "$name-stage" "${d[@]}" exec "$id" bash -ec 'cd /srv/yofc-r323; printf "%s  %s-r325.deb\n" "'$(cat "$e/build-$pkg-sha256")'" "'"$name"'" | sha256sum --status -c -; echo staged'
fi
P=("${d[@]}" exec "$id" bash /srv/yofc-r323/upgrade-guest.sh "$pkg" "$name")
record "$name-baseline" "${P[@]}" baseline
record "$name-upgrade" "${P[@]}" upgrade
record "$name-upgraded-main" "${d[@]}" exec "$id" bash /srv/yofc-r323/main.sh

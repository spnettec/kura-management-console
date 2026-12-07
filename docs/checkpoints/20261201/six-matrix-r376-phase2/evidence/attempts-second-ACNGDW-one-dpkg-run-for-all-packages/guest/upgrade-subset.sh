#!/bin/bash
# R376 guest, run as root: upgrade every package of the installed subset to its successor package in one dpkg run,
# with Kura stopped, then start Kura again. Same-source successors only (release commit, higher version).
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
say() { printf '%s  %s\n' "$(date '+%H:%M:%S')" "$*"; }
subset=$1
has() { [[ "$subset" == *"$1"* ]]; }
cd /srv/yofc-r376
before=$(dpkg-query -W -f='${Package} ${Version}\n' kura-core kura-networking kura-management-ui kura-deployment kura-wires kura-management-agent 2>/dev/null | sort || true)
roles=()
has C && roles+=(core); has N && roles+=(networking); has G && roles+=(gwt); has D && roles+=(deployment); has W && roles+=(wires); has A && roles+=(agent)
say "== upgrade subset $subset: ${roles[*]} =="
say "before: $(printf "%s" "$before" | tr "\n" ";")"
if has C; then systemctl stop kura.service; say "kura stopped"; fi
debs=(); for r in "${roles[@]}"; do debs+=("$PWD/succ-$r.deb"); done
dpkg -i "${debs[@]}"
test -z "$(dpkg --audit)"
for r in "${roles[@]}"; do
    name=$(dpkg-deb -f "succ-$r.deb" Package)
    test "$(dpkg-query -W -f='${db:Status-Status}' "$name")" = installed
    test "$(dpkg-query -W -f='${Version}' "$name")" = "$(dpkg-deb -f "succ-$r.deb" Version)"
    dpkg-query -W -f='${Package} ${db:Status-Status} ${Version}\n' "$name"
done
touch upgraded
if has C; then systemctl start kura.service; say "kura started"; fi
say "== upgrade done =="

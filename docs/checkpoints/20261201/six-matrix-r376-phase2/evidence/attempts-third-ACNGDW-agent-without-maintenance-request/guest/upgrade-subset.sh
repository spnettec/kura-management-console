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
# The product's own upgrade order (R302, R354, R367): Kura stopped, the agent stopped explicitly (its fence), Core
# alone first (an addon's Pre-Depends needs Core configured), then the addons together, then the agent.
if has C; then systemctl stop kura.service; say "kura stopped"; fi
if has A; then systemctl stop kura-management-agent-v2.service; say "agent stopped"; fi
test -z "$(dpkg --audit)"
if has C; then dpkg -i "$PWD/succ-core.deb"; fi
addons=(); has N && addons+=("$PWD/succ-networking.deb"); has G && addons+=("$PWD/succ-gwt.deb"); has D && addons+=("$PWD/succ-deployment.deb"); has W && addons+=("$PWD/succ-wires.deb")
if test "${#addons[@]}" -gt 0; then dpkg -i "${addons[@]}"; fi
if has A; then dpkg -i "$PWD/succ-agent.deb"; fi
test -z "$(dpkg --audit)"
for r in "${roles[@]}"; do
    name=$(dpkg-deb -f "succ-$r.deb" Package)
    test "$(dpkg-query -W -f='${db:Status-Status}' "$name")" = installed
    test "$(dpkg-query -W -f='${Version}' "$name")" = "$(dpkg-deb -f "succ-$r.deb" Version)"
    dpkg-query -W -f='${Package} ${db:Status-Status} ${Version}\n' "$name"
done
touch upgraded
if has A; then systemctl start kura-management-agent-v2.service; say "agent started"; fi
if has C; then systemctl start kura.service; say "kura started"; fi
say "== upgrade done =="

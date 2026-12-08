#!/bin/bash
# R401 host driver: the four-gateway final verification on the release set with the Core 1011f51307 (the recovery Main
# service starts before the launch directory exists), the other five packages and the console image as in R391/R397,
# through the installer's own entry point. OrbStack Debian 13 guests x4 (GATEWAY_4_KIND=orb), a compose project of its
# own. Scene bookkeeping is included; teardown only after a passing run (a failed scene is left for diagnosis).
set -uo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
R="$PWD/.management-restart-20261201/four-gateway-r401"; S="$R/evidence/scene"; P=yofc-r401
mkdir -p "$S"
docker --context orbstack ps -a --format '{{.ID}} {{.Names}} {{.Status}}' > "$S/before-docker"
orbctl list > "$S/before-orb"
prlctl list -o uuid --no-header > "$S/before-parallels"
df -k /Users/heyoulin > "$S/host-before"
orb -m yofc-publication-r21-20261201 -u root stat -c 'Root %d:%i' / > "$S/r21-root-before"
cd kura-management-console/docs/e2e-scripts-20261126
export GATEWAY_MANIFEST="$R/gateway-manifest.json" E2E_ROOT="$R/root-run1" GATEWAY_4_KIND=orb GWT_LOCAL_PORT=18460 \
       COMPOSE_PROJECT=$P PG_CONTAINER=$P-pg PKG_IMAGE=yofc-agent-packager:acceptance-r24-20261201
echo "=== r401 start $(date '+%Y-%m-%d %H:%M:%S')" > "$R/run1.log"
bash ./00-run-all.sh >> "$R/run1.log" 2>&1
rc=$?
echo "00-run-all rc=$rc $(date +%H:%M:%S)" >> "$R/run1.log"
orbctl list > "$S/after-run-orb"
docker --context orbstack ps -a --filter name=$P --format '{{.Names}} {{.Status}}' > "$S/after-run-docker"
if [ "$rc" -eq 0 ]; then
    cp "$R/run1.log" "$E2E_ROOT/transcript.log"
    bash ./07-screenshots.sh > "$R/run7-screenshots.log" 2>&1; echo "07-screenshots rc=$?" >> "$R/run7-screenshots.log"
    python3 -B check-run.py "$E2E_ROOT" --manifest "$GATEWAY_MANIFEST" > "$R/check-run.log" 2>&1; echo "check-run rc=$?" >> "$R/check-run.log"
fi
# the host httpd that served this round's share directory is stopped with the round (a stale one blocks the next start)
for pid in $(lsof -tiTCP:18999 -sTCP:LISTEN 2>/dev/null); do
    if lsof -a -p "$pid" -d cwd -Fn 2>/dev/null | grep -q "$R/"; then kill "$pid" && echo "httpd $pid stopped" >> "$R/run1.log"; fi
done
if [ "$rc" -ne 0 ]; then echo "=== r401 stopped at 00-run-all rc=$rc $(date +%H:%M:%S); scene kept for diagnosis"; exit "$rc"; fi
for gw in yofc-gw-1 yofc-gw-2 yofc-gw-3 yofc-gw-4; do orbctl stop "$gw" >/dev/null 2>&1; done
for gw in yofc-gw-1 yofc-gw-2 yofc-gw-3 yofc-gw-4; do orbctl delete "$gw" -f >/dev/null 2>&1; done
cd /Users/heyoulin/iot-kura-develop/git/kura-management-console/docker
docker --context orbstack compose --project-name $P down --volumes --remove-orphans >/dev/null 2>&1
docker --context orbstack rm -f $P-pg >/dev/null 2>&1
sleep 2
docker --context orbstack network rm ${P}_default >/dev/null 2>&1
cd /Users/heyoulin/iot-kura-develop/git
{ echo "orbstack machines:"; orbctl list; echo "$P containers: $(docker --context orbstack ps -a --filter name=$P -q | wc -l | tr -d ' ')"; echo "$P volumes: $(docker --context orbstack volume ls --format '{{.Name}}' | grep -c $P)"; echo "listeners on 18443/18444/18999: $(lsof -nP -iTCP -sTCP:LISTEN 2>/dev/null | grep -cE ':(18443|18444|18999) ')"; } > "$S/after-teardown"
orb -m yofc-publication-r21-20261201 -u root stat -c 'Root %d:%i' / > "$S/r21-root-after"
docker --context orbstack ps -a --format '{{.ID}} {{.Names}} {{.Status}}' > "$S/after-docker"
df -k /Users/heyoulin > "$S/host-after"
cat "$S/after-teardown"
echo "=== r401 run done rc=$rc $(date +%H:%M:%S)"

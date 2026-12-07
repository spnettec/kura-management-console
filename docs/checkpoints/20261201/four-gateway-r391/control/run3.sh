#!/bin/bash
# R391 host driver: the four-gateway final verification on the exact release set of the moved tags (Core 1a23894,
# Networking 3b40be2, Agent 23508ca, GWT e03c807, Deployment a893fa5, Wires 36b6aff; the console image of the tag),
# with the installer's own entry point. OrbStack Debian 13 guests x4 (GATEWAY_4_KIND=orb), a compose project of its own.
set -uo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
R="$PWD/.management-restart-20261201/four-gateway-r391"
cd kura-management-console/docs/e2e-scripts-20261126
export GATEWAY_MANIFEST="$R/gateway-manifest.json" E2E_ROOT="$R/root-run3" GATEWAY_4_KIND=orb GWT_LOCAL_PORT=18460 \
       COMPOSE_PROJECT=yofc-r391 PG_CONTAINER=yofc-r391-pg PKG_IMAGE=yofc-agent-packager:acceptance-r24-20261201
echo "=== r391 run3 start $(date '+%Y-%m-%d %H:%M:%S')" > "$R/run3.log"
bash ./00-run-all.sh >> "$R/run3.log" 2>&1
rc=$?
echo "00-run-all rc=$rc $(date +%H:%M:%S)" >> "$R/run3.log"
cp "$R/run3.log" "$E2E_ROOT/transcript.log"
if [ "$rc" -ne 0 ]; then echo "=== r391 stopped at 00-run-all rc=$rc $(date +%H:%M:%S)"; exit "$rc"; fi
bash ./07-screenshots.sh > "$R/run7-screenshots.log" 2>&1; echo "07-screenshots rc=$?" >> "$R/run7-screenshots.log"
python3 -B check-run.py "$E2E_ROOT" --manifest "$GATEWAY_MANIFEST" > "$R/check-run.log" 2>&1; echo "check-run rc=$?" >> "$R/check-run.log"
# the host httpd that served this round's share directory is stopped with the round (a stale one blocks the next start)
for pid in $(lsof -tiTCP:18999 -sTCP:LISTEN 2>/dev/null); do
    if lsof -a -p "$pid" -d cwd -Fn 2>/dev/null | grep -q "$R/"; then kill "$pid" && echo "httpd $pid stopped"; fi
done
echo "=== r391 run done $(date +%H:%M:%S)"

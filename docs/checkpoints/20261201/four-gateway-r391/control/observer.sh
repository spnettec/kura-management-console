#!/bin/bash
# R391 observer: waits for the first gateway's forward (port 18460), then reads the server side with curl every 5 s and
# loads the login page in a second browser. Read-only; writes only under the given directory.
set -uo pipefail
out=$1; mkdir -p "$out"
for i in $(seq 1 1200); do lsof -nP -iTCP:18460 -sTCP:LISTEN >/dev/null 2>&1 && break; sleep 2; done
echo "$(date +%H:%M:%S) forward up" > "$out/server.log"
node /Users/heyoulin/iot-kura-develop/git/.management-restart-20261201/four-gateway-r391/control/observe.mjs "$out" "$2" > "$out/browser.log" 2>&1 &
for i in $(seq 1 60); do
    a=$(curl -sk -o /tmp/r391-auth.html -w '%{http_code} %{size_download} %{time_starttransfer}' --max-time 8 https://127.0.0.1:18460/admin/auth 2>/dev/null)
    n=$(curl -sk -o /tmp/r391-nocache.js -w '%{http_code} %{size_download} %{time_starttransfer}' --max-time 8 https://127.0.0.1:18460/admin/login/login.nocache.js 2>/dev/null)
    c=$(grep -o '[0-9A-F]\{32\}\.cache\.js' /tmp/r391-nocache.js 2>/dev/null | head -1)
    r=""; if test -n "$c"; then r=$(curl -sk -o /dev/null -w '%{http_code} %{size_download} %{time_starttransfer}' --max-time 8 "https://127.0.0.1:18460/admin/login/$c" 2>/dev/null); fi
    echo "$(date +%H:%M:%S) auth[$a] nocache[$n] cache[${c:-?}: $r]" >> "$out/server.log"
    lsof -nP -iTCP:18460 -sTCP:LISTEN >/dev/null 2>&1 || break
    sleep 5
done
wait
echo "$(date +%H:%M:%S) observer done" >> "$out/server.log"

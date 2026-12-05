#!/bin/bash
set -euo pipefail
systemctl restart kura.service
for attempt in $(seq 1 60); do c=$(curl -k -s -o /dev/null -w '%{http_code}' --max-time 2 https://127.0.0.1/ || true); test "$c" = 200 -o "$c" = 302 && break; sleep 2; done
test "$c" = 200 -o "$c" = 302
echo "https=$c"; systemctl show -p MainPID -p InvocationID kura

#!/bin/bash
# R365 guest: the Agent's own status once the installer has initialized it.
set -euo pipefail
id=$(python3 -c 'import json; print(json.load(open("/var/lib/kura-management-agent-admin/initialization.json"))["operationId"])')
python3 /usr/lib/kura-management-agent/runtime_setup.py status --request-id "$id" > /srv/yofc-r365/agent-status.json
python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print("Agent", {k: d.get(k) for k in ("state", "currentReadiness", "kuraAvailable")}); assert d["state"]=="APPLIED" and d["currentReadiness"]=="READY"' /srv/yofc-r365/agent-status.json
echo "services: $(systemctl is-active kura kura-management-agent-v2 kura-key-recovery | paste -sd' ')"

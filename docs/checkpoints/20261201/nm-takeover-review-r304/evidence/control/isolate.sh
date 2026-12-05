set -euo pipefail
umask 077
cd /srv/yofc-r277
phase=r303iso
review() { python3 -B -c "
import json
from pathlib import Path
exec(compile(Path('commissioning-probe.py').read_text().split('from time import sleep')[0], 's', 'exec'))
r=call('network.nm.writer.handover',{'action':'review'}); print('review ->', json.dumps(r)[:160])"; }
review
bash session.sh "$phase" >/dev/null 2>&1
cp "read-$phase.json" "read-$phase-0.json"
# step 1: drop the IPv6 NAT rules only
python3 - "$phase" <<'PY'
import json, sys
phase = sys.argv[1]; d = json.load(open(f"read-{phase}-0.json"))
for c in d["configs"]:
    if c["pid"] == "org.eclipse.kura.net.admin.ipv6.FirewallConfigurationServiceIPv6":
        c["properties"]["firewall.ipv6.nat"] = {"type": "STRING", "value": ""}
    c["properties"] = {k: v for k, v in c["properties"].items() if k not in ("service.pid", "component.id", "component.name", "kura.service.pid")}
json.dump(d, open(f"put-{phase}-1.json", "w"))
PY
bash session.sh "$phase" "put-$phase-1.json" 2>&1 | grep -E "^put" | paste -sd' '; echo "(step 1: firewall.ipv6.nat cleared)"; review
cp "read-$phase.json" "read-$phase-1.json"
# step 2: additionally disable the second WAN (both families)
python3 - "$phase" <<'PY'
import json, sys
phase = sys.argv[1]; d = json.load(open(f"read-{phase}-1.json"))
for c in d["configs"]:
    if c["pid"] == "org.eclipse.kura.net.admin.NetworkConfigurationService":
        p = c["properties"]
        p["net.interface.y277wan2.config.ip4.status"] = {"type": "STRING", "value": "netIPv4StatusDisabled"}
        p["net.interface.y277wan2.config.ip6.status"] = {"type": "STRING", "value": "netIPv6StatusDisabled"}
json.dump(d, open(f"put-$phase-2.json", "w"))
PY
bash session.sh "$phase" "put-$phase-2.json" 2>&1 | grep -E "^put" | paste -sd' '; echo "(step 2: y277wan2 disabled)"; sleep 5; review
cp "read-$phase.json" "read-$phase-2.json"

set -uo pipefail
cd /srv/yofc-r297
python3 - <<'PY'
import json
d=json.load(open('read-before.json'))
print(type(d).__name__, list(d)[:5] if isinstance(d,dict) else len(d))
for c in d.get('configs',d if isinstance(d,list) else []):
    pid=c.get('pid'); 
    if pid and 'Firewall' in pid:
        print(pid, {k:v for k,v in c['properties'].items() if 'nat' in k.lower() or 'policy' in k.lower()})
print([c.get('pid') for c in d.get('configs',[])][:40])
PY
ls rest-cookie-* rest-xsrf-header-* 2>/dev/null; test -s fixture-password && echo has-fixture-password
nmcli -g ipv6.method,ipv6.addresses,ipv6.gateway,ipv6.route-metric,ipv6.dns-priority connection show kura-y289wan-connection | paste -sd' '
cat /var/lib/kura-management-nm-writer/nm-ownership/confirmed.json | head -c 400; echo
ls /srv/yofc-r297 | sed -n 80,200p | paste -sd' '

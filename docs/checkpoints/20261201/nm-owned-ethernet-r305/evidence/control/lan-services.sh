set -euo pipefail
umask 077
cd /srv/yofc-r304
phase=r305lan
bash session.sh "$phase" >/dev/null 2>&1   # login + GET only (no request file)
python3 - "$phase" <<'PY'
import json, sys
phase = sys.argv[1]
d = json.load(open(f"read-{phase}.json"))
def typed(value, kind): return {"type": kind, "value": value}
for c in d["configs"]:
    p = c["properties"]
    if c["pid"] == "org.eclipse.kura.net.admin.NetworkConfigurationService":
        names = [n for n in p["net.interfaces"]["value"].split(",") if n]
        if "y304lan" not in names: names.append("y304lan")
        p["net.interfaces"] = typed(",".join(names), "STRING")
        p["net.interface.y304lan.type"] = typed("ETHERNET", "STRING")
        for k, v, t in (("dhcpClient4.enabled", False, "BOOLEAN"), ("ip4.status", "netIPv4StatusEnabledLAN", "STRING"), ("ip4.address", "192.0.2.1", "STRING"),
                        ("ip4.prefix", 24, "SHORT"), ("ip6.status", "netIPv6StatusEnabledLAN", "STRING"), ("ip6.address", "2001:db8:304:1::1", "STRING"),
                        ("ip6.prefix", 64, "SHORT"), ("ip6.address.method", "netIPv6MethodManual", "STRING")):
            p[f"net.interface.y304lan.config.{k}"] = typed(v, t)
        for k, v, t in (("dhcpServer4.enabled", True, "BOOLEAN"), ("dhcpServer4.passDns", True, "BOOLEAN"), ("dhcpServer4.rangeStart", "192.0.2.110", "STRING"),
                        ("dhcpServer4.rangeEnd", "192.0.2.115", "STRING"), ("dhcpServer4.prefix", 24, "SHORT"), ("dhcpServer4.defaultLeaseTime", 3600, "INTEGER"),
                        ("dhcpServer4.maxLeaseTime", 3600, "INTEGER")):
            p[f"net.interface.y304lan.config.{k}"] = typed(v, t)
        keep = {k: v for k, v in p.items() if not k.startswith("service.") and k not in ("component.id", "component.name", "kura.service.pid")}
        c["properties"] = keep
    elif c["pid"] == "org.eclipse.kura.net.admin.FirewallConfigurationService":
        p["firewall.open.ports"] = typed("67,udp,0.0.0.0/0,y304lan,,,,#;53,udp,192.0.2.0/24,y304lan,,,,#;53,tcp,192.0.2.0/24,y304lan,,,,#", "STRING")
    else:
        p["firewall.ipv6.open.ports"] = typed(p["firewall.ipv6.open.ports"]["value"] + ";53,udp,2001:db8:275:1::/64,y304lan,,,,#;53,tcp,2001:db8:275:1::/64,y304lan,,,,#", "STRING")
json.dump(d, open(f"put-{phase}.json", "w"))
PY
bash session.sh "$phase" "put-$phase.json" 2>&1 | grep -E "^(put|get|login|xsrf|password)" | paste -sd' '
python3 - "$phase" <<'PY'
import json, sys
d = json.load(open(f"read-{sys.argv[1]}-after.json")) if False else json.load(open(f"read-{sys.argv[1]}.json"))
c, = (x for x in d["configs"] if x["pid"] == "org.eclipse.kura.net.admin.NetworkConfigurationService")
print({k.split("config.")[-1]: v["value"] for k, v in c["properties"].items() if "y304lan" in k and "dhcpServer4" in k})
PY
for i in $(seq 1 40); do a=$(systemctl is-active kura-dhcp named | paste -sd,); test "$a" = "active,active" && break; sleep 2; done
echo "kura-dhcp named: $(systemctl is-active kura-dhcp named | paste -sd' ')  kura $(systemctl is-active kura)"
ss -H -ltnup 2>/dev/null | grep -E ":53 |:67 " | awk '{print $1, $5}' | sort -u | paste -sd' '

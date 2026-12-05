import json, sys, subprocess
phase = 'r305wan'
body = json.load(open('read-before.json'))
def typed(v, t): return {"type": t, "value": v}
for c in body["configs"]:
    p = c["properties"]
    if c["pid"] == "org.eclipse.kura.net.admin.NetworkConfigurationService":
        cur = json.load(open('read-r305lan.json'))
        cc, = (x for x in cur["configs"] if x["pid"] == c["pid"]); p = cc["properties"]
        p["net.interfaces"] = typed("y304lan,eth0", "STRING")
        p["net.interface.eth0.type"] = typed("ETHERNET", "STRING")
        for k, v, t in (("dhcpClient4.enabled", True, "BOOLEAN"), ("ip4.status", "netIPv4StatusEnabledWAN", "STRING"), ("ip6.status", "netIPv6StatusEnabledWAN", "STRING")):
            p[f"net.interface.eth0.config.{k}"] = typed(v, t)
        c["properties"] = {k: v for k, v in p.items() if k not in ("service.pid", "component.id", "component.name", "kura.service.pid")}
    else:
        c["properties"] = {k: v for k, v in p.items() if k not in ("service.pid", "component.id", "component.name", "kura.service.pid")}
json.dump(body, open(f'put-{phase}.json', 'w')); print("body ok")

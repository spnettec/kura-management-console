import json, subprocess, copy
base = json.load(open('read-before.json'))
cur = json.load(open('read-r305wan.json'))
net, = (c for c in cur['configs'] if c['pid'] == 'org.eclipse.kura.net.admin.NetworkConfigurationService')
def typed(v, t): return {"type": t, "value": t and v}
def props(src, **kv):
    p = {k: v for k, v in src.items() if k not in ("service.pid", "component.id", "component.name", "kura.service.pid")}
    for k, (v, t) in kv.items(): p[k] = {"type": t, "value": v}
    return p
eth0 = {"net.interface.eth0.type": ("ETHERNET", "STRING"), "net.interface.eth0.config.dhcpClient4.enabled": (True, "BOOLEAN"),
        "net.interface.eth0.config.ip4.status": ("netIPv4StatusEnabledWAN", "STRING"), "net.interface.eth0.config.ip6.status": ("netIPv6StatusEnabledWAN", "STRING")}
lan_v4 = {"net.interfaces": ("y304lan,eth0", "STRING"), **eth0, "net.interface.y304lan.type": ("ETHERNET", "STRING"),
          "net.interface.y304lan.config.dhcpClient4.enabled": (False, "BOOLEAN"), "net.interface.y304lan.config.ip4.status": ("netIPv4StatusEnabledLAN", "STRING"),
          "net.interface.y304lan.config.ip4.address": ("192.0.2.1", "STRING"), "net.interface.y304lan.config.ip4.prefix": (24, "SHORT"),
          "net.interface.y304lan.config.ip6.status": ("netIPv6StatusDisabled", "STRING")}
dhcp = {"net.interface.y304lan.config.dhcpServer4.enabled": (True, "BOOLEAN"), "net.interface.y304lan.config.dhcpServer4.passDns": (True, "BOOLEAN"),
        "net.interface.y304lan.config.dhcpServer4.rangeStart": ("192.0.2.110", "STRING"), "net.interface.y304lan.config.dhcpServer4.rangeEnd": ("192.0.2.115", "STRING"),
        "net.interface.y304lan.config.dhcpServer4.prefix": (24, "SHORT"), "net.interface.y304lan.config.dhcpServer4.defaultLeaseTime": (3600, "INTEGER"),
        "net.interface.y304lan.config.dhcpServer4.maxLeaseTime": (3600, "INTEGER")}
v6 = {"net.interface.y304lan.config.ip6.status": ("netIPv6StatusEnabledLAN", "STRING"), "net.interface.y304lan.config.ip6.address": ("2001:db8:304:1::1", "STRING"),
      "net.interface.y304lan.config.ip6.prefix": (64, "SHORT"), "net.interface.y304lan.config.ip6.address.method": ("netIPv6MethodManual", "STRING")}
steps = [("0-eth0-wan-only", {"net.interfaces": ("eth0", "STRING"), **eth0}, False), ("a-lan-v4", lan_v4, False), ("b-dhcp", {**lan_v4, **dhcp}, False), ("c-v6-lan", {**lan_v4, **dhcp, **v6}, False), ("d-open-ports", {**lan_v4, **dhcp, **v6}, True)]
for label, kv, ports in steps:
    body = copy.deepcopy(base)
    for c in body['configs']:
        if c['pid'] == 'org.eclipse.kura.net.admin.NetworkConfigurationService':
            c['properties'] = props(net['properties'], **kv)
        elif ports:
            if c['pid'] == 'org.eclipse.kura.net.admin.FirewallConfigurationService':
                c['properties'] = props(c['properties'], **{"firewall.open.ports": ("67,udp,0.0.0.0/0,y304lan,,,,#;53,udp,192.0.2.0/24,y304lan,,,,#;53,tcp,192.0.2.0/24,y304lan,,,,#", "STRING")})
            else:
                c['properties'] = props(c['properties'], **{"firewall.ipv6.open.ports": (c['properties']["firewall.ipv6.open.ports"]["value"] + ";53,udp,2001:db8:304:1::/64,y304lan,,,,#;53,tcp,2001:db8:304:1::/64,y304lan,,,,#", "STRING")})
        else:
            c['properties'] = props(c['properties'])
    json.dump(body, open('put-r305bis.json', 'w'))
    out = subprocess.run(['bash', 'session.sh', 'r305bis', 'put-r305bis.json'], capture_output=True, text=True)
    status = [l for l in out.stderr.splitlines() if l.startswith('put-')]
    r = subprocess.run(['python3', 'review-only.py'], capture_output=True, text=True)
    print(label, status[-1] if status else out.stderr[-200:], r.stdout.strip()[-70:], flush=True)

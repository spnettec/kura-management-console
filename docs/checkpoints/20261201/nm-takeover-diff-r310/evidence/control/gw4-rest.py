import json, subprocess
phase = 'r305bis'
subprocess.run(['bash', 'session.sh', 'before'], capture_output=True, text=True)
subprocess.run(['bash', 'session.sh', phase], capture_output=True, text=True)
body = json.load(open(f'read-{phase}.json')); NET = 'org.eclipse.kura.net.admin.NetworkConfigurationService'
t = lambda v, k: {"type": k, "value": v}
for c in body['configs']:
    p = {k: v for k, v in c['properties'].items() if k not in ("service.pid", "component.id", "component.name", "kura.service.pid")}
    if c['pid'] == NET:
        p['net.interfaces'] = t("y310vlan,y310wan", "STRING"); p['net.interface.y310vlan.type'] = t("VLAN", "STRING"); p['net.interface.y310wan.type'] = t("VLAN", "STRING")
        for k, v, k2 in (("vlan.parent", "y310trunk", "STRING"), ("vlan.id", 1310, "INTEGER"), ("dhcpClient4.enabled", False, "BOOLEAN"),
                         ("ip4.status", "netIPv4StatusEnabledLAN", "STRING"), ("ip4.address", "192.0.2.1", "STRING"), ("ip4.prefix", 24, "SHORT"),
                         ("ip6.status", "netIPv6StatusEnabledLAN", "STRING"), ("ip6.address", "2001:db8:307:1::1", "STRING"), ("ip6.prefix", 64, "SHORT"),
                         ("ip6.address.method", "netIPv6MethodManual", "STRING"), ("dhcpServer4.enabled", True, "BOOLEAN"), ("dhcpServer4.passDns", True, "BOOLEAN"),
                         ("dhcpServer4.rangeStart", "192.0.2.110", "STRING"), ("dhcpServer4.rangeEnd", "192.0.2.115", "STRING"), ("dhcpServer4.prefix", 24, "SHORT"),
                         ("dhcpServer4.defaultLeaseTime", 3600, "INTEGER"), ("dhcpServer4.maxLeaseTime", 3600, "INTEGER"), ("nat.enabled", True, "BOOLEAN")):
            p[f'net.interface.y310vlan.config.{k}'] = t(v, k2)
        for k, v, k2 in (("vlan.parent", "y310trunk", "STRING"), ("vlan.id", 1311, "INTEGER"), ("dhcpClient4.enabled", False, "BOOLEAN"),
                         ("ip4.status", "netIPv4StatusEnabledWAN", "STRING"), ("ip4.address", "198.51.100.1", "STRING"), ("ip4.prefix", 24, "SHORT"),
                         ("ip4.dnsServers", "198.51.100.2", "STRING"), ("ip6.status", "netIPv6StatusDisabled", "STRING")):
            p[f'net.interface.y310wan.config.{k}'] = t(v, k2)
    elif 'ipv6' in c['pid']:
        p['firewall.ipv6.open.ports'] = t(p['firewall.ipv6.open.ports']['value'] + ";53,udp,2001:db8:307:1::/64,y310vlan,,,,#;53,tcp,2001:db8:307:1::/64,y310vlan,,,,#", "STRING")
    else:
        p['firewall.open.ports'] = t("67,udp,0.0.0.0/0,y310vlan,,,,#;53,udp,192.0.2.0/24,y310vlan,,,,#;53,tcp,192.0.2.0/24,y310vlan,,,,#", "STRING")
    c['properties'] = p
json.dump(body, open(f'put-{phase}.json', 'w'))
out = subprocess.run(['bash', 'session.sh', phase, f'put-{phase}.json'], capture_output=True, text=True)
print('put', [l for l in out.stderr.splitlines() if l.startswith('put-')][-1:], flush=True)

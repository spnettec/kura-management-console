import json, subprocess
phase = 'r305bis'
subprocess.run(['bash', 'session.sh', phase], capture_output=True, text=True)
body = json.load(open(f'read-{phase}.json')); NET = 'org.eclipse.kura.net.admin.NetworkConfigurationService'
t = lambda v, k: {"type": k, "value": v}
for c in body['configs']:
    p = {k: v for k, v in c['properties'].items() if k not in ("service.pid", "component.id", "component.name", "kura.service.pid")}
    if c['pid'] == NET:
        p['net.interfaces'] = t("y306vlan,y306wan", "STRING"); p['net.interface.y306wan.type'] = t("VLAN", "STRING")
        for k, v, k2 in (("vlan.parent", "y306trunk", "STRING"), ("vlan.id", 1307, "INTEGER"), ("dhcpClient4.enabled", False, "BOOLEAN"),
                         ("ip4.status", "netIPv4StatusEnabledWAN", "STRING"), ("ip4.address", "198.51.100.1", "STRING"), ("ip4.prefix", 24, "SHORT"),
                         ("ip4.dnsServers", "198.51.100.2", "STRING"), ("ip6.status", "netIPv6StatusDisabled", "STRING")):
            p[f'net.interface.y306wan.config.{k}'] = t(v, k2)
        p['net.interface.y306vlan.config.nat.enabled'] = t(True, "BOOLEAN")
    c['properties'] = p
json.dump(body, open(f'put-{phase}.json', 'w'))
out = subprocess.run(['bash', 'session.sh', phase, f'put-{phase}.json'], capture_output=True, text=True)
print('put', [l for l in out.stderr.splitlines() if l.startswith('put-')][-1:], open(f'write-{phase}.json').read()[:200], flush=True)

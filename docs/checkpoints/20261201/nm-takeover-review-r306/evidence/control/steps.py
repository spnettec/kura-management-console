import json, subprocess, sys
phase = 'r305bis'
subprocess.run(['bash', 'session.sh', phase], capture_output=True, text=True)
cur = json.load(open(f'read-{phase}.json'))
NET = 'org.eclipse.kura.net.admin.NetworkConfigurationService'
def strip(p): return {k: v for k, v in p.items() if k not in ("service.pid", "component.id", "component.name", "kura.service.pid")}
def put(body, tag):
    json.dump(body, open(f'put-{phase}.json', 'w'))
    out = subprocess.run(['bash', 'session.sh', phase, f'put-{phase}.json'], capture_output=True, text=True)
    status = [l for l in out.stderr.splitlines() if l.startswith('put-')]
    print(tag, status[-1] if status else out.stderr[-160:], open(f'write-{phase}.json').read()[:160] if status and not status[-1].endswith('200') else '', flush=True)
def review():
    r = subprocess.run(['python3', 'review-only.py'], capture_output=True, text=True); print('  review ->', r.stdout.strip()[-60:], flush=True)
step = sys.argv[1]
if step == '1':
    body = json.load(open(f'read-{phase}.json'))
    for c in body['configs']:
        c['properties'] = strip(c['properties'])
        if c['pid'] == NET:
            p = c['properties']
            p = {k: v for k, v in p.items() if 'eth0' not in k}
            p['net.interfaces'] = {"type": "STRING", "value": "y304lan"}; c['properties'] = p
    put(body, 'step1 drop eth0')
elif step == '2':
    body = json.load(open(f'read-{phase}.json'))
    for c in body['configs']:
        c['properties'] = strip(c['properties'])
        if c['pid'] == NET:
            p = c['properties']
            p = {k: v for k, v in p.items() if 'y304lan' not in k}
            t = lambda v, k: {"type": k, "value": v}
            p['net.interfaces'] = t("y304vlan", "STRING")
            p['net.interface.y304vlan.type'] = t("VLAN", "STRING")
            for k, v, k2 in (("vlan.parent", "y304trunk", "STRING"), ("vlan.id", 1304, "INTEGER"), ("dhcpClient4.enabled", False, "BOOLEAN"),
                             ("ip4.status", "netIPv4StatusEnabledLAN", "STRING"), ("ip4.address", "192.0.2.1", "STRING"), ("ip4.prefix", 24, "SHORT"),
                             ("ip6.status", "netIPv6StatusEnabledLAN", "STRING"), ("ip6.address", "2001:db8:304:1::1", "STRING"), ("ip6.prefix", 64, "SHORT"),
                             ("ip6.address.method", "netIPv6MethodManual", "STRING"), ("dhcpServer4.enabled", True, "BOOLEAN"), ("dhcpServer4.passDns", True, "BOOLEAN"),
                             ("dhcpServer4.rangeStart", "192.0.2.110", "STRING"), ("dhcpServer4.rangeEnd", "192.0.2.115", "STRING"), ("dhcpServer4.prefix", 24, "SHORT"),
                             ("dhcpServer4.defaultLeaseTime", 3600, "INTEGER"), ("dhcpServer4.maxLeaseTime", 3600, "INTEGER")):
                p[f'net.interface.y304vlan.config.{k}'] = t(v, k2)
            c['properties'] = p
    put(body, 'step2 vlan-only')

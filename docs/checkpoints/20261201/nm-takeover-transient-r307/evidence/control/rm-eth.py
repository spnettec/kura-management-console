import json, subprocess
phase = 'r305bis'
subprocess.run(['bash', 'session.sh', phase], capture_output=True, text=True)
body = json.load(open(f'read-{phase}.json')); NET = 'org.eclipse.kura.net.admin.NetworkConfigurationService'
for c in body['configs']:
    p = {k: v for k, v in c['properties'].items() if k not in ("service.pid", "component.id", "component.name", "kura.service.pid")}
    if c['pid'] == NET:
        p = {k: v for k, v in p.items() if 'y306eth' not in k}; p['net.interfaces'] = {"type": "STRING", "value": "y306vlan,y306wan"}; c['properties'] = p
json.dump(body, open(f'put-{phase}.json', 'w'))
out = subprocess.run(['bash', 'session.sh', phase, f'put-{phase}.json'], capture_output=True, text=True)
print('put', [l for l in out.stderr.splitlines() if l.startswith('put-')][-1:], flush=True)

import json, subprocess
cur = json.load(open('read-r305bis.json'))
net, = (c for c in cur['configs'] if c['pid'] == 'org.eclipse.kura.net.admin.NetworkConfigurationService')
p = {k: v for k, v in net['properties'].items() if k not in ("service.pid", "component.id", "component.name", "kura.service.pid") and "eth0" not in k}
p["net.interfaces"] = {"type": "STRING", "value": "y304lan"}
p["net.interface.y304lan.type"] = {"type": "STRING", "value": "VLAN"}
p["net.interface.y304lan.config.vlan.parent"] = {"type": "STRING", "value": "y304trunk"}
p["net.interface.y304lan.config.vlan.id"] = {"type": "INTEGER", "value": 1304}
body = copy = json.load(open('read-r305bis.json'))
for c in body['configs']:
    if c['pid'] == 'org.eclipse.kura.net.admin.NetworkConfigurationService': c['properties'] = p
    else: c['properties'] = {k: v for k, v in c['properties'].items() if k not in ("service.pid", "component.id", "component.name", "kura.service.pid")}
json.dump(body, open('put-r305vlan.json', 'w')); print('body ok')

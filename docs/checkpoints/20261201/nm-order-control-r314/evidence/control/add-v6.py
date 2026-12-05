import json, subprocess
phase='r314v6'
subprocess.run(['bash','session.sh',phase],capture_output=True,text=True)
body=json.load(open(f'read-{phase}.json')); NET='org.eclipse.kura.net.admin.NetworkConfigurationService'
t=lambda v,k:{"type":k,"value":v}
for c in body['configs']:
    p={k:v for k,v in c['properties'].items() if k not in ("service.pid","component.id","component.name","kura.service.pid")}
    if c['pid']==NET:
        p['net.interface.y289lan4.config.ip6.status']=t('netIPv6StatusEnabledLAN','STRING')
        p['net.interface.y289lan4.config.ip6.address']=t('2001:db8:236::1','STRING')
        p['net.interface.y289lan4.config.ip6.prefix']=t(64,'SHORT')
        p['net.interface.y289lan4.config.ip6.address.method']=t('netIPv6MethodManual','STRING')
    c['properties']=p
json.dump(body,open(f'put-{phase}.json','w'))
out=subprocess.run(['bash','session.sh',phase,f'put-{phase}.json'],capture_output=True,text=True)
print('put',[l for l in out.stderr.splitlines() if l.startswith('put-')][-1:], open(f'write-{phase}.json').read()[:160], flush=True)

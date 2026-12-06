"""Build the WatchdogService update from the last read-back: only the watchdog properties are touched."""
import json, sys
source, target, enabled = sys.argv[1], sys.argv[2], sys.argv[3] == 'true'
pid = 'org.eclipse.kura.watchdog.WatchdogService'
cfg = [c for c in json.load(open(source))['configs'] if c['pid'] == pid]
if not cfg:
    props = {}
else:
    props = dict(cfg[0]['properties'])
    for key in ('service.pid', 'component.id', 'component.name', 'kura.service.pid'): props.pop(key, None)
def put(key, kind, value): props[key] = {'type': kind, 'value': value}
put('enabled', 'BOOLEAN', enabled); put('failOnUnavailableDevice', 'BOOLEAN', enabled)
put('watchdogDevice', 'STRING', '/dev/watchdog'); put('watchdogMode', 'STRING', 'direct')
json.dump({'takeSnapshot': False, 'configs': [{'pid': pid, 'properties': props}]}, open(target, 'w'))
print({k: props[k]['value'] for k in ('enabled', 'failOnUnavailableDevice', 'watchdogDevice', 'watchdogMode')})

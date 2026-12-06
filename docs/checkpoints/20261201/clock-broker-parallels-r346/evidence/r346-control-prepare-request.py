"""Build the ClockService update: java-ntp against the fixture NTP server, no RTC write."""
import json, sys
source, target = sys.argv[1], sys.argv[2]
body = json.load(open(source))
pid = 'org.eclipse.kura.clock.ClockService'
config = [c for c in body['configs'] if c['pid'] == pid]
assert len(config) == 1, len(config)
props = config[0]['properties']
for key in ('service.pid', 'component.id', 'component.name', 'kura.service.pid'):
    props.pop(key, None)
def put(key, value):
    kind = props[key]['type'] if key in props else 'STRING'
    props[key] = {'type': kind, 'value': value}
put('enabled', False) if len(sys.argv) > 3 and sys.argv[3] == 'restore' else put('enabled', True); put('clock.provider', 'java-ntp'); put('clock.ntp.host', sys.argv[4] if len(sys.argv) > 4 else '127.0.0.1'); put('clock.ntp.port', 123)
put('clock.set.hwclock', False); put('clock.ntp.timeout', 3000); put('clock.ntp.max-retry', 0)
out = {'takeSnapshot': False, 'configs': [{'pid': pid, 'properties': props}]}
json.dump(out, open(target, 'w'))
print({k: props[k] for k in ('enabled', 'clock.provider', 'clock.ntp.host', 'clock.ntp.port', 'clock.set.hwclock')})

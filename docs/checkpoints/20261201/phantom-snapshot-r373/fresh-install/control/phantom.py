#!/usr/bin/env python3
# R373: read-only check that the Core deb built from kura 9b62139d88 no longer ships the three factory configurations
# of components this branch does not ship (CloudService, DataService, MqttDataTransport). Product REST and files only;
# nothing is configured, updated or written apart from the session login.
import hashlib
import http.client
import json
import os
import re
import secrets
import ssl
import subprocess
import sys
import time

OUT = '/srv/yofc-r373'
label = sys.argv[1]


def sh(*a, **k):
    return subprocess.run(a, capture_output=True, check=True, **k).stdout


def spki_sha256(der):
    pub = sh('openssl', 'x509', '-inform', 'DER', '-pubkey', '-noout', input=der)
    return hashlib.sha256(sh('openssl', 'pkey', '-pubin', '-outform', 'der', input=pub)).hexdigest()


for attempt in range(90):   # the HTTPS listener comes up some seconds after the service is active
    probe = subprocess.run(['openssl', 's_client', '-connect', '127.0.0.1:443', '-showcerts'], input=b'', capture_output=True)
    if probe.returncode == 0 and b'BEGIN CERTIFICATE' in probe.stdout:
        break
    time.sleep(1)
else:
    raise SystemExit('the HTTPS listener did not come up')
pem = probe.stdout
pem1 = pem[pem.index(b'-----BEGIN CERTIFICATE-----'):pem.index(b'-----END CERTIFICATE-----') + len(b'-----END CERTIFICATE-----')]
PIN = spki_sha256(sh('openssl', 'x509', '-in', '/dev/stdin', '-outform', 'DER', input=pem1))
ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE


class Session:
    def __init__(self):
        self.cookie, self.token = '', ''

    def call(self, method, path, body=None, xsrf=True, content_type='application/json'):
        c = http.client.HTTPSConnection('127.0.0.1', 443, context=ctx, timeout=120)
        h = {'Accept': 'application/json'}
        if self.cookie:
            h['Cookie'] = self.cookie
        if body is not None:
            h['Content-Type'] = content_type
        if xsrf and self.token:
            h['X-XSRF-Token'] = self.token
        c.connect()
        assert spki_sha256(c.sock.getpeercert(True)) == PIN, 'server public key differs from the pinned one'
        c.request(method, path, body=body if body is None or isinstance(body, bytes) else json.dumps(body).encode(), headers=h)
        r = c.getresponse()
        data = r.read()
        for k, v in r.getheaders():
            if k.lower() == 'set-cookie':
                self.cookie = v.split(';')[0]
        c.close()
        try:
            j = json.loads(data) if data else None
        except ValueError:
            j = None
        return r.status, j, data[:200].decode('utf-8', 'replace')


def password():
    p = OUT + '/fixture-password'
    return open(p).read().strip() if os.path.exists(p) else 'admin'


def login(s):
    st, j, raw = s.call('POST', '/services/session/v1/login/password', {'username': 'admin', 'password': password()})
    assert st == 200, (st, raw)
    st, j2, raw = s.call('GET', '/services/session/v1/xsrfToken'); assert st == 200, (st, raw); s.token = j2['xsrfToken']
    if j.get('passwordChangeNeeded'):
        new = 'FixtureA9!' + secrets.token_urlsafe(24)
        open(OUT + '/fixture-password', 'w').write(new)
        st, _, raw = s.call('POST', '/services/session/v1/changePassword', {'currentPassword': 'admin', 'newPassword': new})
        assert st in (200, 204), (st, raw)
        st, j, raw = s.call('POST', '/services/session/v1/login/password', {'username': 'admin', 'password': new}); assert st == 200, (st, raw)
        st, j2, raw = s.call('GET', '/services/session/v1/xsrfToken'); assert st == 200, (st, raw); s.token = j2['xsrfToken']
        print('first login: administrator password changed to a fixture password')
    assert not j.get('passwordChangeNeeded')



import glob
PH = ('org.eclipse.kura.data.DataService', 'org.eclipse.kura.cloud.CloudService', 'org.eclipse.kura.core.data.transport.mqtt.MqttDataTransport')
result = {'label': label}
result['core'] = sh('dpkg-query', '-W', '-f=${Package} ${Version} ${Status}', 'kura-core').decode()
print('installed Core:', result['core'])
from xml.etree import ElementTree as ET
result['snapshots'] = []
for path in sorted(glob.glob('/opt/eclipse/kura/**/snapshot_*.xml', recursive=True)):
    pids = [e.get('pid') for e in ET.parse(path).getroot().iter() if e.tag.endswith('configuration')]
    sha = hashlib.sha256(open(path, 'rb').read()).hexdigest()
    result['snapshots'].append({'path': path, 'configurations': len(pids), 'phantom': [p for p in pids if p in PH], 'sha256': sha})
    print('%-62s configurations %2d  phantom %s  sha256 %s…' % (path.replace('/opt/eclipse/kura/', 'kura/'), len(pids), [p.rsplit('.', 1)[-1] for p in pids if p in PH], sha[:16]))
result['tracker_jar'] = hashlib.sha256(open('/opt/eclipse/kura/plugins/4s/org.eclipse.kura.core.configuration-3.0.0-SNAPSHOT.jar', 'rb').read()).hexdigest()
print('installed configuration bundle sha256:', result['tracker_jar'])
s = Session()
login(s)
st, inv, raw = s.call('GET', '/services/inventory/v1/bundles'); assert st == 200, (st, raw)
result['bundles'] = len(inv['bundles']); result['h2_provider'] = next(b['state'] for b in inv['bundles'] if b['name'] == 'org.eclipse.kura.db.h2db.provider')
print('bundles: %d; H2 provider bundle state: %s' % (result['bundles'], result['h2_provider']))
st, cfg, raw = s.call('GET', '/services/configuration/v2/configurableComponents/configurations'); assert st == 200, (st, raw)
tracked = sorted(c['pid'] for c in cfg['configs'])
result['tracked'] = tracked
result['phantom_tracked'] = sorted(set(tracked) & set(PH))
result['without_definition'] = sorted(c['pid'] for c in cfg['configs'] if not c.get('definition'))
print('tracked instances: %d; phantom among them: %s; tracked without a definition: %s' % (len(tracked), result['phantom_tracked'], result['without_definition']))
st, ui, raw = s.call('GET', '/services/configuration/v2/configurableComponents'); assert st == 200, (st, raw)
listed = sorted(ui['pids'] if isinstance(ui, dict) and 'pids' in ui else [x if isinstance(x, str) else x.get('pid') for x in (ui if isinstance(ui, list) else ui.get('configs', ui.get('items', [])))])
result['listed'] = len(listed); result['phantom_listed'] = sorted(set(listed) & set(PH))
print('configurable components listed by the product REST: %d; phantom among them: %s' % (len(listed), result['phantom_listed']))
st, fac, raw = s.call('GET', '/services/configuration/v2/factoryComponents'); assert st == 200, (st, raw)
result['factories'] = len(fac['pids'])
print('factories listed: %d' % result['factories'])
klog = open('/var/log/kura.log', encoding='utf-8', errors='replace').read()
registered = set(re.findall(r'Registering metatype pid: (\S+) \.\.\.', klog))
result['registered'] = len(registered)
result['ignored_ocd'] = klog.count('ignored as OCD')
result['phantom_log_lines'] = sorted({p for p in PH if p in klog})
print('definitions registered in this life and before (Kura log): %d; "ignored as OCD" lines: %d; Kura log lines naming a phantom pid: %s'
      % (result['registered'], result['ignored_ocd'], result['phantom_log_lines']))
json.dump(result, open(OUT + '/phantom-%s.json' % label, 'w'), indent=1, sort_keys=True)
print('PHANTOM ' + json.dumps({k: result[k] for k in ('phantom_tracked', 'phantom_listed', 'without_definition', 'factories', 'registered', 'ignored_ocd', 'phantom_log_lines', 'h2_provider', 'bundles')}, sort_keys=True))
print('done check')

#!/usr/bin/env python3
# R379 (from R369): the AB PLC deployment package (the R208 artifact built from the yofc-iot lineage, SHA-256 e67d47fb…) on the
# release set: uploaded through the product's deployment REST, loaded, a Driver and an Asset instantiated through the
# configuration REST, the package uninstalled, a cold boot, the package installed again, the instances cleaned up.
# No PLC emulator is present: the Driver activates and fails to connect, nothing is read from a device.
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

OUT = '/srv/yofc-r379'
phase = sys.argv[1]
DP = 'yofc-iot-apps-abplc'
BSN = 'com.yofc.iot.yofc-iot-apps-abplc'
FACTORY = 'etherip.driver.ABPlcDriver'
DRIVER, ASSET = 'r379-ab', 'r379-ab-asset'
DP_FILE = OUT + '/yofc-iot-apps-abplc_0.0.1-SNAPSHOT.dp'
DP_SHA = 'e67d47fb8a58cc0fec469bd95cd8ecebb6ceb16f5dd3ce8355247c70fe4c1ecc'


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


def get(s, path):
    for attempt in range(60):   # REST servlets are registered a few seconds after the HTTPS listener at boot
        st, j, raw = s.call('GET', path)
        if st == 200:
            return j
        if st != 404 or attempt == 59:
            break
        time.sleep(2)
    assert st == 200, (path, st, raw)
    return j


def packages(s): return {p['name']: p['version'] for p in get(s, '/services/deploy/v2')}
def bundles(s): return {b['name']: b['state'] for b in get(s, '/services/inventory/v1/bundles')['bundles']}
def factories(s): return set(get(s, '/services/configuration/v2/factoryComponents')['pids'])
def tracked(s): return set(get(s, '/services/configuration/v2/configurableComponents')['pids'])
def configuration(s, pid):
    return next((c for c in get(s, '/services/configuration/v2/configurableComponents/configurations')['configs'] if c['pid'] == pid), None)


def wait_for(s, label, condition, seconds=180):
    end = time.time() + seconds
    while time.time() < end:
        if condition():
            print('awaited: ' + label); return
        time.sleep(2)
    raise SystemExit('timed out waiting for: ' + label)


def upload(s):
    assert hashlib.sha256(open(DP_FILE, 'rb').read()).hexdigest() == DP_SHA
    boundary = 'r371' + secrets.token_hex(12)
    body = (('--%s\r\nContent-Disposition: form-data; name="file"; filename="yofc-iot-apps-abplc_0.0.1-SNAPSHOT.dp"\r\n'
             'Content-Type: application/octet-stream\r\n\r\n' % boundary).encode() + open(DP_FILE, 'rb').read()
            + ('\r\n--%s--\r\n' % boundary).encode())
    for attempt in range(60):   # the deployment servlet is registered a few seconds after the HTTPS listener at boot
        st, j, raw = s.call('POST', '/services/deploy/v2/_upload', body, content_type='multipart/form-data; boundary=' + boundary)
        if st != 404 or attempt == 59:
            break
        time.sleep(2)
    print('upload through POST /services/deploy/v2/_upload: HTTP %s %s' % (st, raw.strip()))
    assert st == 200 and 'REQUEST_RECEIVED' in raw, (st, raw)


def kura_log_lines(pattern):
    return [l.rstrip()[:220] for l in open('/var/log/kura.log', encoding='utf-8', errors='replace') if re.search(pattern, l)]


def snapshot_has(pid):
    files = sorted([f for f in os.listdir('/opt/eclipse/kura/user/snapshots') if f.endswith('.xml')], key=lambda f: os.path.getmtime(os.path.join('/opt/eclipse/kura/user/snapshots', f)))
    latest = os.path.join('/opt/eclipse/kura/user/snapshots', files[-1])
    text = open(latest, encoding='utf-8', errors='replace').read()
    return ('<esf:configuration pid="%s"' % pid) in text, os.path.basename(latest)


def instances(s):
    driver, asset = configuration(s, DRIVER), configuration(s, ASSET)
    print('driver instance: %s' % ({k: v['value'] for k, v in driver['properties'].items() if k in ('hostIp', 'port', 'slot', 'kura.service.pid')} if driver else None))
    print('asset instance: %s' % ({k: v['value'] for k, v in asset['properties'].items() if k in ('driver.pid', 'kura.service.pid')} if asset else None))
    return driver, asset


s = Session()
login(s)
if phase == 'before':
    print('packages: %s' % packages(s)); assert DP not in packages(s)
    b = bundles(s); print('bundles: %d; the DP bundle present: %s' % (len(b), BSN in b)); assert BSN not in b
    print('driver factory registered: %s; instances tracked: %s' % (FACTORY in factories(s), {DRIVER, ASSET} & tracked(s)))
    assert FACTORY not in factories(s) and not {DRIVER, ASSET} & tracked(s)
elif phase == 'install':
    upload(s)
    wait_for(s, 'the package listed', lambda: DP in packages(s))
    print('packages: %s' % packages(s)); assert packages(s)[DP] == '0.0.1.20261203134722'
    wait_for(s, 'the DP bundle ACTIVE', lambda: bundles(s).get(BSN) == 'ACTIVE')
    print('bundle %s: %s' % (BSN, bundles(s)[BSN]))
    wait_for(s, 'the driver factory registered', lambda: FACTORY in factories(s))
    print('driver factory registered: %s' % (FACTORY in factories(s)))
    lines = kura_log_lines(r'(?i)deploy|yofc-iot-apps-abplc')
    print('--- Kura log lines about the deployment (%d), the last 8:' % len(lines))
    for l in lines[-8:]:
        print('   ', l)
    errors = kura_log_lines(r' ERROR ')
    print('ERROR lines in the Kura log so far: %d' % len(errors))
    for l in errors[-5:]:
        print('   ', l)
elif phase == 'instantiate':
    body = {'configs': [
        {'factoryPid': FACTORY, 'pid': DRIVER, 'properties': {'hostIp': {'value': '127.0.0.1', 'type': 'STRING'}, 'port': {'value': 44818, 'type': 'INTEGER'}}},
        {'factoryPid': 'org.eclipse.kura.asset', 'pid': ASSET, 'properties': {'driver.pid': {'value': DRIVER, 'type': 'STRING'}}}], 'takeSnapshot': True}
    st, _, raw = s.call('POST', '/services/configuration/v2/factoryComponents', body)
    print('create the Driver and the Asset through POST /services/configuration/v2/factoryComponents: HTTP %s' % st); assert st == 200, raw
    wait_for(s, 'the Driver instance tracked', lambda: DRIVER in tracked(s))
    wait_for(s, 'the Asset instance tracked', lambda: ASSET in tracked(s))
    instances(s)
    print('both instances tracked: %s' % ({DRIVER, ASSET} <= tracked(s)))
    lines = kura_log_lines(r'(?i)ABPlc|etherip\.driver')
    print('--- Kura log lines of the driver (%d), the last 6 (no PLC is present: connection failures are expected):' % len(lines))
    for l in lines[-6:]:
        print('   ', l)
    print('latest snapshot %s holds the Driver: %s, the Asset: %s' % (snapshot_has(DRIVER)[1], snapshot_has(DRIVER)[0], snapshot_has(ASSET)[0]))
elif phase == 'uninstall':
    st, _, raw = s.call('DELETE', '/services/deploy/v2/' + DP)
    print('DELETE /services/deploy/v2/%s: HTTP %s %s' % (DP, st, raw.strip())); assert st == 200 and 'REQUEST_RECEIVED' in raw, (st, raw)
    wait_for(s, 'the package gone', lambda: DP not in packages(s))
    wait_for(s, 'the DP bundle gone', lambda: BSN not in bundles(s))
    print('packages: %s; the DP bundle present: %s; driver factory registered: %s' % (packages(s), BSN in bundles(s), FACTORY in factories(s)))
    assert FACTORY not in factories(s)
    print('instances still tracked (components deregistered with the package): %s' % ({DRIVER, ASSET} & tracked(s)))
    print('latest snapshot %s still holds the Driver configuration: %s, the Asset configuration: %s' % (snapshot_has(DRIVER)[1], snapshot_has(DRIVER)[0], snapshot_has(ASSET)[0]))
    assert snapshot_has(DRIVER)[0] and snapshot_has(ASSET)[0]
    for l in kura_log_lines(r'(?i)uninstall')[-4:]:
        print('   ', l)
elif phase == 'cold':
    print('packages: %s; the DP bundle present: %s; driver factory registered: %s' % (packages(s), BSN in bundles(s), FACTORY in factories(s)))
    assert DP not in packages(s) and BSN not in bundles(s) and FACTORY not in factories(s)
    print('instances tracked: %s; latest snapshot %s holds the Driver configuration: %s, the Asset configuration: %s' % ({DRIVER, ASSET} & tracked(s), snapshot_has(DRIVER)[1], snapshot_has(DRIVER)[0], snapshot_has(ASSET)[0]))
    assert snapshot_has(DRIVER)[0] and snapshot_has(ASSET)[0]
elif phase == 'reinstall':
    upload(s)
    wait_for(s, 'the package listed again', lambda: DP in packages(s))
    wait_for(s, 'the DP bundle ACTIVE again', lambda: bundles(s).get(BSN) == 'ACTIVE')
    wait_for(s, 'the driver factory registered again', lambda: FACTORY in factories(s))
    wait_for(s, 'the Driver instance back', lambda: DRIVER in tracked(s), 240)
    wait_for(s, 'the Asset instance back', lambda: ASSET in tracked(s), 240)
    print('package %s %s, bundle %s, driver factory %s; both instances tracked again from the retained configuration: %s' % (
        DP, packages(s)[DP], bundles(s)[BSN], FACTORY in factories(s), {DRIVER, ASSET} <= tracked(s)))
    instances(s)
    for l in kura_log_lines(r'(?i)ABPlc|etherip\.driver')[-4:]:
        print('   ', l)
elif phase == 'delete':
    st, _, raw = s.call('DELETE', '/services/configuration/v2/factoryComponents/byPid', {'pids': [ASSET, DRIVER], 'takeSnapshot': True})
    print('delete the two instances: HTTP %s %s' % (st, raw.strip())); assert st == 200, (st, raw)
    print('instances tracked afterwards: %s; snapshot holds the Driver: %s, the Asset: %s' % ({DRIVER, ASSET} & tracked(s), snapshot_has(DRIVER)[0], snapshot_has(ASSET)[0]))
elif phase == 'cleanup':
    st, _, raw = s.call('DELETE', '/services/configuration/v2/factoryComponents/byPid', {'pids': [ASSET, DRIVER], 'takeSnapshot': True})
    print('delete the two instances: HTTP %s %s' % (st, raw.strip())); assert st == 200, (st, raw)
    print('instances tracked afterwards: %s; snapshot holds the Driver: %s, the Asset: %s' % ({DRIVER, ASSET} & tracked(s), snapshot_has(DRIVER)[0], snapshot_has(ASSET)[0]))
    st, _, raw = s.call('DELETE', '/services/deploy/v2/' + DP)
    assert st == 200 and 'REQUEST_RECEIVED' in raw, (st, raw)
    wait_for(s, 'the package gone', lambda: DP not in packages(s)); wait_for(s, 'the DP bundle gone', lambda: BSN not in bundles(s))
    print('packages: %s; the DP bundle present: %s' % (packages(s), BSN in bundles(s)))
json.dump({'phase': phase}, open('%s/dp-%s.json' % (OUT, phase), 'w'))
print('done %s' % phase)

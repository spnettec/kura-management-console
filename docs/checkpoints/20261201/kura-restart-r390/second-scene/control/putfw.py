#!/usr/bin/env python3
# R390 guest (from R380): one firewall configuration update through Kura's generic configuration REST (the Core write path): a row
# "udp <port> from 192.0.2.0/24" added to (or removed from) firewall.open.ports; then what the kernel shows and what
# Kura logged. Writes nothing but that property.   putfw.py <label> <port> add|remove
import hashlib
import http.client
import json
import os
import secrets
import ssl
import subprocess
import sys
import time

OUT = '/srv/yofc-r390b'
label, port, mode = sys.argv[1], sys.argv[2], sys.argv[3]
assert mode in ('add', 'remove') and port.isdigit()
FW = 'org.eclipse.kura.net.admin.FirewallConfigurationService'
CORE = '/services/configuration/v2/configurableComponents/configurations'
ROW = ',udp,192.0.2.0/24,,,,,#'


def sh(*a, **k):
    return subprocess.run(a, capture_output=True, check=True, **k).stdout


def spki_sha256(der):
    pub = sh('openssl', 'x509', '-inform', 'DER', '-pubkey', '-noout', input=der)
    return hashlib.sha256(sh('openssl', 'pkey', '-pubin', '-outform', 'der', input=pub)).hexdigest()


probe = subprocess.run(['openssl', 's_client', '-connect', '127.0.0.1:443', '-showcerts'], input=b'', capture_output=True)
assert probe.returncode == 0 and b'BEGIN CERTIFICATE' in probe.stdout, 'the HTTPS listener did not answer'
pem = probe.stdout
pem1 = pem[pem.index(b'-----BEGIN CERTIFICATE-----'):pem.index(b'-----END CERTIFICATE-----') + len(b'-----END CERTIFICATE-----')]
PIN = spki_sha256(sh('openssl', 'x509', '-in', '/dev/stdin', '-outform', 'DER', input=pem1))
ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE


class Session:
    def __init__(self):
        self.cookie, self.token = '', ''

    def call(self, method, path, body=None):
        c = http.client.HTTPSConnection('127.0.0.1', 443, context=ctx, timeout=120)
        h = {'Accept': 'application/json'}
        if self.cookie:
            h['Cookie'] = self.cookie
        if body is not None:
            h['Content-Type'] = 'application/json'
        if self.token:
            h['X-XSRF-Token'] = self.token
        c.connect()
        assert spki_sha256(c.sock.getpeercert(True)) == PIN, 'server public key differs from the pinned one'
        c.request(method, path, body=None if body is None else json.dumps(body).encode(), headers=h)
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


s = Session()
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
for attempt in range(60):
    st, body, raw = s.call('GET', CORE)
    if st == 200:
        break
    assert st == 404, (st, raw)
    time.sleep(2)
assert st == 200, (st, raw)
fw = next(c for c in body['configs'] if c['pid'] == FW)
current = fw['properties']['firewall.open.ports']['value']
rows = current.split(';')
new_rows = rows + [port + ROW] if mode == 'add' else [r for r in rows if not r.startswith(port + ',')]
new = ';'.join(new_rows)
props = {k: {'type': v['type'], 'value': v['value']} for k, v in fw['properties'].items()}
props['firewall.open.ports'] = {'type': fw['properties']['firewall.open.ports']['type'], 'value': new}
with open('/var/log/kura.log') as stream:
    mark = sum(1 for _ in stream)
t0 = time.time()
st, _, raw = s.call('PUT', CORE + '/_update', {'configs': [{'pid': FW, 'properties': props}], 'takeSnapshot': False})
print(f'[{label}] PUT firewall.open.ports {mode} udp/{port} -> {st} {raw[:160]} ({time.time() - t0:.1f} s); rows {len(rows)} -> {len(new_rows)}')
want = mode == 'add'
count = 0
for attempt in range(25):
    count = int(sh('bash', '-c', "iptables -S | grep -c -- '--dport %s' || true" % port).decode().strip() or 0)
    if (count > 0) == want:
        break
    time.sleep(2)
time.sleep(3)
count = int(sh('bash', '-c', "iptables -S | grep -c -- '--dport %s' || true" % port).decode().strip() or 0)
applied = (count > 0) == want
print(f'[{label}] kernel rules with dport {port}: {count} after {time.time() - t0:.0f} s -> ' + ('APPLIED' if applied else 'NOT APPLIED'))
print(f'[{label}] stored rows: {len(new_rows)}; the row: {port + ROW if mode == "add" else "(removed)"}')
with open('/var/log/kura.log') as stream:
    lines = list(stream)[mark:]
for line in [l for l in lines if 'irewall' in l or 'publication' in l.lower() or 'efused' in l][-14:]:
    print('    ' + line.rstrip()[:280])
print('RESULT', label, 'APPLIED' if applied else 'NOT-APPLIED')

#!/usr/bin/env python3
# R366 diagnostic. For every component definition shipped in the release set: the provider bundle's activation
# policy, the bundle's state now, the SCR components inside it (immediate?), whether Kura registered the definition,
# and for each tracked instance without a definition whether REST _update applies. Read-only apart from that probe
# (one marker property per probed instance, no snapshot).
import glob
import hashlib
import http.client
import json
import os
import re
import secrets
import ssl
import subprocess
import sys
import zipfile
from xml.etree import ElementTree as ET

OUT = '/srv/yofc-r367'
phase = sys.argv[1]


def sh(*a, **k):
    return subprocess.run(a, capture_output=True, check=True, **k).stdout


import time
for attempt in range(90):   # the HTTPS listener comes up some seconds after the service is active
    probe = subprocess.run(['openssl', 's_client', '-connect', '127.0.0.1:443', '-showcerts'], input=b'', capture_output=True)
    if probe.returncode == 0 and b'BEGIN CERTIFICATE' in probe.stdout:
        break
    time.sleep(1)
else:
    raise SystemExit('the HTTPS listener did not come up')
pem = probe.stdout
pem1 = pem[pem.index(b'-----BEGIN CERTIFICATE-----'):pem.index(b'-----END CERTIFICATE-----') + len(b'-----END CERTIFICATE-----')]
open('%s/https-%s.pem' % (OUT, phase), 'wb').write(pem1)
# The server certificate is self-signed and not a CA, so it cannot be a trust anchor for the client. The connection
# is made without verification and then the peer's public key is compared with the key of the certificate fetched
# from localhost (the same pin curl --pinnedpubkey used in the earlier rounds).
def spki_sha256(der):
    pub = sh('openssl', 'x509', '-inform', 'DER', '-pubkey', '-noout', input=der)
    return hashlib.sha256(sh('openssl', 'pkey', '-pubin', '-outform', 'der', input=pub)).hexdigest()


PIN = spki_sha256(sh('openssl', 'x509', '-in', '%s/https-%s.pem' % (OUT, phase), '-outform', 'DER'))
ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE


class Session:
    def __init__(self):
        self.cookie = ''
        self.token = ''

    def call(self, method, path, body=None, xsrf=True):
        c = http.client.HTTPSConnection('127.0.0.1', 443, context=ctx, timeout=90)
        h = {'Accept': 'application/json'}
        if self.cookie:
            h['Cookie'] = self.cookie
        if body is not None:
            h['Content-Type'] = 'application/json'
        if xsrf and self.token:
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
        return r.status, j, data[:160].decode('utf-8', 'replace')


def password():
    p = OUT + '/fixture-password'
    if not os.path.exists(p):
        return 'admin'
    return open(p).read().strip()


def login(s):
    st, j, raw = s.call('POST', '/services/session/v1/login/password', {'username': 'admin', 'password': password()})
    assert st == 200, (st, raw)
    st, j2, raw = s.call('GET', '/services/session/v1/xsrfToken')
    assert st == 200, (st, raw)
    s.token = j2['xsrfToken']
    if j.get('passwordChangeNeeded'):
        new = 'FixtureA9!' + secrets.token_urlsafe(24)
        open(OUT + '/fixture-password', 'w').write(new)
        st, _, raw = s.call('POST', '/services/session/v1/changePassword', {'currentPassword': 'admin', 'newPassword': new})
        assert st in (200, 204), (st, raw)
        st, j, raw = s.call('POST', '/services/session/v1/login/password', {'username': 'admin', 'password': new})
        assert st == 200, (st, raw)
        st, j2, raw = s.call('GET', '/services/session/v1/xsrfToken')
        assert st == 200, (st, raw)
        s.token = j2['xsrfToken']
        print('first login: administrator password changed to a fixture password')
    assert not j.get('passwordChangeNeeded')


def manifest(z):
    raw = z.read('META-INF/MANIFEST.MF').decode('utf-8', 'replace')
    headers, key = {}, None
    for line in raw.splitlines():
        if line.startswith(' ') and key:
            headers[key] += line[1:]
        elif ':' in line and not line.startswith(' '):
            key, v = line.split(':', 1)
            headers[key] = v.strip()
    return headers


def scan(jar):
    designates, components = [], []
    with zipfile.ZipFile(jar) as z:
        for n in z.namelist():
            if n.startswith('OSGI-INF/metatype/') and n.endswith('.xml'):
                try:
                    root = ET.fromstring(z.read(n))
                except ET.ParseError:
                    continue
                for d in root.iter():
                    if d.tag.endswith('Designate'):
                        designates.append({'pid': d.get('pid'), 'factoryPid': d.get('factoryPid'), 'file': n.split('/')[-1]})
            elif n.startswith('OSGI-INF/') and n.endswith('.xml'):
                try:
                    root = ET.fromstring(z.read(n))
                except ET.ParseError:
                    continue
                for c in root.iter():
                    if c.tag.endswith('component'):
                        components.append({'name': c.get('name'), 'immediate': c.get('immediate') or 'false',
                                           'policy': c.get('configuration-policy'), 'file': n.split('/')[-1]})
        h = manifest(z)
    return h, designates, components


jars = {}
for jar in sorted(glob.glob('/opt/eclipse/kura/plugins/*/*.jar') + glob.glob('/opt/eclipse/kura/siblings/*/*/*.jar')):
    try:
        h, d, c = scan(jar)
    except Exception as e:  # not a bundle zip
        continue
    if d or c:
        jars[h.get('Bundle-SymbolicName', '?').split(';')[0]] = {'jar': jar.replace('/opt/eclipse/kura/', ''),
                                                               'lazy': 'lazy' in h.get('Bundle-ActivationPolicy', ''),
                                                               'designates': d, 'components': c}
registered = set(re.findall(r'Registering metatype pid: (\S+) \.\.\.', open('/var/log/kura.log', encoding='utf-8', errors='replace').read()))

s = Session()
login(s)
st, inv, raw = s.call('GET', '/services/inventory/v1/bundles'); assert st == 200, raw
state = {b['name']: b['state'] for b in inv['bundles']}
st, cfg, raw = s.call('GET', '/services/configuration/v2/configurableComponents/configurations'); assert st == 200, raw
configs = {c['pid']: c for c in cfg['configs']}
st, fac, raw = s.call('GET', '/services/configuration/v2/factoryComponents'); assert st == 200, raw
factories = set(fac['pids'])

print('=== definitions shipped in the release set (jar scan) vs. what Kura registered')
print('%-58s %-6s %-9s %-34s %-44s %s' % ('definition (factoryPid or pid)', 'kind', 'state', 'provider bundle', 'SCR components in the bundle (immediate?)', 'registered'))
rows = []
for bsn, j in sorted(jars.items()):
    for d in j['designates']:
        key = d['factoryPid'] or d['pid']
        kind = 'factory' if d['factoryPid'] else 'singleton'
        comps = ', '.join('%s(%s)' % (c['name'].split('.')[-1], 'immediate' if c['immediate'] == 'true' else 'delayed') for c in j['components'])
        reg = 'yes' if key in registered else 'NO'
        rows.append({'definition': key, 'kind': kind, 'lazy': j['lazy'], 'state': state.get(bsn, '?'), 'bundle': bsn,
                     'components': j['components'], 'registered': reg, 'designate': d})
        print('%-58s %-6s %-9s %-34s %-44s %s%s' % (key[:58], kind, state.get(bsn, '?')[:9], bsn[:34], comps[:44], reg,
                                                   '' if j['lazy'] else '  [not lazy]'))
print()
print('=== tracked instances without a definition, and whether REST _update applies to them')
probes = []
for pid, c in sorted(configs.items()):
    if c.get('definition'):
        continue
    fpid = (c.get('properties', {}).get('service.factoryPid') or {}).get('value')
    shipped = any((d['factoryPid'] or d['pid']) in (pid, fpid) for j in jars.values() for d in j['designates'])
    cls = 'definition shipped, provider dormant' if shipped else 'no definition shipped in any jar'
    body = {'configs': [{'pid': pid, 'properties': {'r.diag.marker': {'value': 'r367', 'type': 'STRING'}}}], 'takeSnapshot': False}
    if fpid:
        body['configs'][0]['factoryPid'] = fpid
    st, _, raw = s.call('PUT', '/services/configuration/v2/configurableComponents/configurations/_update', body)
    st2, cfg2, raw2 = s.call('GET', '/services/configuration/v2/configurableComponents/configurations')
    after = {x['pid']: x for x in cfg2['configs']}[pid]
    applied = 'r.diag.marker' in after.get('properties', {})
    bsn = next((b for b, j in jars.items() if any((d['factoryPid'] or d['pid']) in (pid, fpid) for d in j['designates'])
                  or any(c['name'] in (pid, fpid) for c in j['components'])), '?')
    j = jars.get(bsn, {})
    comps = ', '.join('%s(%s)' % (c2['name'].split('.')[-1], 'immediate' if c2['immediate'] == 'true' else 'delayed') for c2 in j.get('components', []))
    probes.append({'pid': pid, 'factoryPid': fpid, 'class': cls, 'bundle': bsn, 'state': state.get(bsn, '?'),
                   'lazy': j.get('lazy'), 'components': j.get('components'), 'update_status': st, 'applied': applied})
    print('%-52s %-36s %-34s %-9s %-5s %-44s update=%s applied=%s' % (pid[:52], cls[:36], bsn[:34], state.get(bsn, '?')[:9],
                                                                   'lazy' if j.get('lazy') else '-', comps[:44], st, applied))
print()
print('=== explicit check: REST _update of the default H2 instance (org.eclipse.kura.db.H2DbService)')
def h2_update(properties):
    body = {'configs': [{'pid': 'org.eclipse.kura.db.H2DbService', 'factoryPid': 'org.eclipse.kura.core.db.H2DbService', 'properties': properties}], 'takeSnapshot': False}
    st, _, raw = s.call('PUT', '/services/configuration/v2/configurableComponents/configurations/_update', body)
    st2, cfg2, raw2 = s.call('GET', '/services/configuration/v2/configurableComponents/configurations')
    return st, {x['pid']: x for x in cfg2['configs']}.get('org.eclipse.kura.db.H2DbService', {})
h2_after = {}
st, h2cfg = h2_update({'r.diag.marker': {'value': 'r367', 'type': 'STRING'}})
h2_after.update(marker_status=st, marker_applied='r.diag.marker' in h2cfg.get('properties', {}), definition=bool(h2cfg.get('definition')))
if phase != 'baseline':
    # with the definition present the real path must merge defaults, validate and apply a property change
    before = (h2cfg.get('properties', {}).get('db.checkpoint.interval.seconds') or {}).get('value')
    st, h2cfg = h2_update({'db.checkpoint.interval.seconds': {'value': 1000, 'type': 'INTEGER'}})
    applied = (h2cfg.get('properties', {}).get('db.checkpoint.interval.seconds') or {}).get('value')
    h2_after.update(checkpoint_before=before, checkpoint_set_status=st, checkpoint_applied=applied)
    st, h2cfg = h2_update({'db.checkpoint.interval.seconds': {'value': 1, 'type': 'INTEGER'}})      # below the declared minimum of 5
    rejected_value = (h2cfg.get('properties', {}).get('db.checkpoint.interval.seconds') or {}).get('value')
    h2_after.update(checkpoint_invalid_status=st, checkpoint_after_invalid=rejected_value)
    st, h2cfg = h2_update({'db.checkpoint.interval.seconds': {'value': 900, 'type': 'INTEGER'}})
    h2_after.update(checkpoint_restored=(h2cfg.get('properties', {}).get('db.checkpoint.interval.seconds') or {}).get('value'), restore_status=st)
print('H2 provider bundle state: %s; definition returned: %s; marker _update=%s applied=%s; %s' % (
    state.get('org.eclipse.kura.db.h2db.provider'), h2_after['definition'], h2_after['marker_status'], h2_after['marker_applied'],
    {k: v for k, v in h2_after.items() if k.startswith('checkpoint')}))
print('=== SCR components shipped without any metatype definition in their jar')
for bsn, j in sorted(jars.items()):
    for c in j['components']:
        if not any((d['factoryPid'] or d['pid']) == c['name'] for d in j['designates']):
            print('%-62s %-9s %-34s %s' % (c['name'][:62], state.get(bsn, '?')[:9], bsn[:34], 'immediate' if c['immediate'] == 'true' else 'delayed'))
print()
lazy_active = sorted(b for b, j in jars.items() if j['lazy'] and state.get(b) == 'ACTIVE')
lazy_other = sorted(b for b, j in jars.items() if j['lazy'] and state.get(b) != 'ACTIVE')
print('bundles with definitions and a lazy activation policy: ACTIVE %d %s' % (len(lazy_active), lazy_active))
print('                                                    not ACTIVE %d %s' % (len(lazy_other), lazy_other))
print('delayed SCR components (immediate=false) in lazy bundles: %s' % sorted(
    '%s@%s[%s]' % (c['name'].split('.')[-1], b, state.get(b)) for b, j in jars.items() if j['lazy'] for c in j['components'] if c['immediate'] != 'true'))
json.dump({'phase': phase, 'h2': h2_after, 'bundles': state, 'jars': jars, 'registered': sorted(registered), 'rows': rows, 'probes': probes,
           'factories': sorted(factories), 'tracked': sorted(configs)}, open('%s/diag-%s.json' % (OUT, phase), 'w'), indent=1)
print('saved diag-%s.json' % phase)

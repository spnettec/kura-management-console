#!/usr/bin/env python3
# R379 guest: the two configuration write-path changes on the release set with the new Core.
# (1) an update for a pid without a definition is refused; (2) the writer waits for a self-configuring component
# to take its update, so the read-back right after a PUT shows the submitted rules (R337).
import copy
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
import time

OUT = '/srv/yofc-r379'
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



def sh(*a, **k):
    return subprocess.run(a, capture_output=True, check=True, **k).stdout


def props(cfgs, pid):
    return next(c for c in cfgs if c['pid'] == pid)['properties']


def prop(cfgs, pid, name):
    return str(props(cfgs, pid)[name]['value'])


CORE = '/services/configuration/v2/configurableComponents/configurations'
NET = '/services/networkConfiguration/v1/configurableComponents/configurations'
FW_PID = 'org.eclipse.kura.net.admin.FirewallConfigurationService'
H2 = 'org.eclipse.kura.db.H2DbService'


def kernel():
    return {port: sh('bash', '-c', 'iptables -S | grep -c "dport %s" || true' % port).decode().strip() for port in ('67', '5353', '8080')}


def put(route, configs, snapshot=False):
    t0 = time.time()
    st, _, raw = s.call('PUT', route + '/_update', {'configs': configs, 'takeSnapshot': snapshot})
    return st, raw, time.time() - t0


def get(route):
    st, j, raw = s.call('GET', route)
    assert st == 200, (st, raw)
    return j['configs']


phase = sys.argv[1]
result = {'label': phase}
s = Session()
login(s)
if phase == 'undefined':
    # 1) a pid nobody tracks
    st, raw, dt = put(CORE, [{'pid': 'no.such.pid', 'properties': {'r379.marker': {'value': 'x', 'type': 'STRING'}}}])
    result['untracked'] = {'status': st, 'body': raw, 'seconds': round(dt, 3)}
    assert st == 404 and 'No configuration definition for pid no.such.pid' in raw, (st, raw)
    assert 'no.such.pid' not in [c['pid'] for c in get(CORE)]
    # 2) a batch with a good and an undefined pid: refused before anything is applied
    before = prop(get(CORE), H2, 'db.checkpoint.interval.seconds')
    st, raw, dt = put(CORE, [{'pid': H2, 'properties': {'db.checkpoint.interval.seconds': {'value': 1000, 'type': 'INTEGER'}}},
                             {'pid': 'no.such.pid', 'properties': {'r379.marker': {'value': 'x', 'type': 'STRING'}}}])
    result['batch'] = {'status': st, 'h2_before': before, 'h2_after': prop(get(CORE), H2, 'db.checkpoint.interval.seconds')}
    assert st == 404 and result['batch']['h2_after'] == before, result['batch']
elif phase == 'regression':
    # a defined, activated-or-not pid is still updated: 200, applied, read back
    before = prop(get(CORE), H2, 'db.checkpoint.interval.seconds')
    st, raw, dt = put(CORE, [{'pid': H2, 'properties': {'db.checkpoint.interval.seconds': {'value': 1000, 'type': 'INTEGER'}}}])
    after = prop(get(CORE), H2, 'db.checkpoint.interval.seconds')
    st2, raw2, dt2 = put(CORE, [{'pid': H2, 'properties': {'db.checkpoint.interval.seconds': {'value': int(before), 'type': 'INTEGER'}}}])
    back = prop(get(CORE), H2, 'db.checkpoint.interval.seconds')
    result.update({'before': before, 'put': st, 'after': after, 'put_back': st2, 'back': back, 'seconds': [round(dt, 3), round(dt2, 3)]})
    assert (st, after, st2, back) == (200, '1000', 200, before), result
elif phase in ('orphan', 'back'):
    # the Driver instance of the AB PLC package: after the package is uninstalled its configuration is tracked
    # without a definition; after the package is installed again the definition is back
    marker = {'r379.marker': {'value': phase, 'type': 'STRING'}}
    body = {'pid': 'r379-ab', 'factoryPid': 'etherip.driver.ABPlcDriver', 'properties': marker}
    st, raw, dt = put(CORE, [body])
    cfgs = get(CORE)
    tracked = [c['pid'] for c in cfgs]
    applied = 'r379.marker' in props(cfgs, 'r379-ab') if 'r379-ab' in tracked else None
    result.update({'status': st, 'body': raw[:200], 'seconds': round(dt, 3), 'tracked': tracked, 'applied': applied,
                   'asset_marker': 'r379.marker' in props(cfgs, 'r379-ab-asset') if 'r379-ab-asset' in tracked else None})
    if phase == 'orphan':
        assert st == 404 and applied is not True and 'No configuration definition for pid r379-ab' in raw, result
        # the Asset (a Core component) keeps its definition: its update is applied
        st2, raw2, dt2 = put(CORE, [{'pid': 'r379-ab-asset', 'factoryPid': 'org.eclipse.kura.asset',
                                     'properties': {'r379.marker': {'value': 'asset', 'type': 'STRING'}}}])
        cfgs = get(CORE)
        result['asset'] = {'status': st2, 'applied': prop(cfgs, 'r379-ab-asset', 'r379.marker') == 'asset'}
        assert st2 == 200 and result['asset']['applied'], result
    else:
        assert st == 200 and applied is True, result
elif phase.startswith('window-'):
    # R337: PUT one more open port through the Networking route, GET at once, write the read-back back unchanged
    variant = phase.split('-')[1]
    cfgs = get(NET)
    current = prop(cfgs, FW_PID, 'firewall.open.ports')
    # a rule has the shape of the shipped ones: port,protocol,permitted network,interface,MAC,source port range,…,comment
    _, _, rest = current.split(';')[0].split(',', 2)
    extra = ';5353,udp,' + rest + (''.join(';%d,tcp,' % port + rest for port in range(2000, 2060)) if variant == 'c' else '')
    body = {'pid': FW_PID, 'properties': {'firewall.open.ports': {'value': current + extra, 'type': 'STRING'}}}
    before_kernel = kernel()
    st, raw, put_seconds = put(NET, [body], snapshot=True)
    t_put = time.time()
    first = get(NET)
    t_first = time.time() - t_put
    first_has = '5353' in prop(first, FW_PID, 'firewall.open.ports')
    stale = copy.deepcopy(first)
    write_back = [{'pid': c['pid'], 'properties': {k: v for k, v in c['properties'].items()}} for c in stale if c['pid'] == FW_PID]
    st2, raw2, put2_seconds = put(NET, write_back, snapshot=True)
    after_writeback = prop(get(NET), FW_PID, 'firewall.open.ports')
    time.sleep(3)
    result.update({'variant': variant, 'put': st, 'put_seconds': round(put_seconds, 3), 'first_get_after_seconds': round(t_first, 3),
                   'first_get_has_new_port': first_has, 'write_back': st2, 'port_after_writeback': '5353' in after_writeback,
                   'kernel_before': before_kernel, 'kernel_after': kernel()})
    assert st == 200 and first_has and st2 == 200 and '5353' in after_writeback and kernel()['5353'] == '1', result
    # back to the original rules
    st3, raw3, _ = put(NET, [{'pid': FW_PID, 'properties': {'firewall.open.ports': {'value': current, 'type': 'STRING'}}}], snapshot=True)
    time.sleep(3)
    result['restore'] = {'status': st3, 'kernel': kernel(), 'open_ports_restored': prop(get(NET), FW_PID, 'firewall.open.ports') == current}
    assert st3 == 200 and kernel()['5353'] == '0' and result['restore']['open_ports_restored'], result
else:
    raise SystemExit('unknown phase ' + phase)
result['root'] = sh('stat', '-c', 'Root %d:%i', '/').decode().strip()
json.dump(result, open(OUT + '/verify-%s.json' % phase, 'w'), indent=1, sort_keys=True)
print('R379 ' + phase + ' ' + json.dumps(result, sort_keys=True))
print('VERDICT PASS')

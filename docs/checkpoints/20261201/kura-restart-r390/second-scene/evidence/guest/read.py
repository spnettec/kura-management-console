#!/usr/bin/env python3
# R376 guest readings for one subset: installed packages, unit states, the bundles of every installed sibling
# package and its REST probe, the bundles of the components that must be absent, effective rules, root device.
# Read-only apart from the session login (the first login sets a fixture password).
import glob
import zipfile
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

OUT = '/srv/yofc-r390b'
label = sys.argv[1]


def sh(*a, **k):
    return subprocess.run(a, capture_output=True, check=True, **k).stdout


def spki_sha256(der):
    pub = sh('openssl', 'x509', '-inform', 'DER', '-pubkey', '-noout', input=der)
    return hashlib.sha256(sh('openssl', 'pkey', '-pubin', '-outform', 'der', input=pub)).hexdigest()


PIN = None


def ensure_pin():
    # The HTTPS listener comes up some seconds after the service is active; a subset without Kura has none and
    # never reaches this function. The server certificate is self-signed and not a CA, so the connection is made
    # without verification and the peer's public key is compared with the key of the certificate fetched here.
    global PIN
    if PIN is not None:
        return
    for attempt in range(90):
        probe = subprocess.run(['openssl', 's_client', '-connect', '127.0.0.1:443', '-showcerts'], input=b'', capture_output=True)
        if probe.returncode == 0 and b'BEGIN CERTIFICATE' in probe.stdout:
            break
        time.sleep(1)
    else:
        raise SystemExit('the HTTPS listener did not come up')
    pem = probe.stdout
    first = pem.index(b'-----BEGIN CERTIFICATE-----')
    last = pem.index(b'-----END CERTIFICATE-----') + len(b'-----END CERTIFICATE-----')
    PIN = spki_sha256(sh('openssl', 'x509', '-in', '/dev/stdin', '-outform', 'DER', input=pem[first:last]))

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE



def repin():
    global PIN
    PIN = None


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
        ensure_pin()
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



def guest(*a, check=True):
    return subprocess.run(a, capture_output=True, check=check)


def out(*a):
    r = guest(*a, check=False)
    return r.stdout.decode('utf-8', 'replace')


ROLES = {'C': ('kura-core', None), 'A': ('kura-management-agent', None), 'N': ('kura-networking', 'networking'),
         'G': ('kura-management-ui', 'management-ui'), 'D': ('kura-deployment', 'deployment'), 'W': ('kura-wires', 'wires')}
PROBE = {'N': '/services/networkConfiguration/v1/configurableComponents', 'D': '/services/deploy/v2', 'W': '/services/wire/v1/graph/snapshot', 'G': '/'}
ORDER = 'ACNGDW'
label, expect = sys.argv[1], ''.join(c for c in ORDER if c in sys.argv[2])
r = {'label': label, 'expect': expect}
installed = {}
for role, (package, _) in ROLES.items():
    q = guest('dpkg-query', '-W', '-f=${db:Status-Status}', package, check=False)
    installed[role] = q.returncode == 0 and q.stdout.decode().strip() in ('installed', 'unpacked', 'half-configured', 'half-installed')
r['installed'] = ''.join(c for c in ORDER if installed[c])
r['status'] = {role: out('dpkg-query', '-W', '-f=${db:Status-Status}', ROLES[role][0]).strip() for role in ORDER if installed[role]}
interrupted_role = sys.argv[4] if len(sys.argv) > 4 else ''      # phase 4: this package is stopped in its maintainer scripts
r['audit'] = out('dpkg', '--audit').strip()
r['root'] = out('stat', '-c', 'Root %d:%i', '/').strip()
r['sibling_dirs'] = sorted(p for p in os.listdir('/opt/eclipse/kura/siblings') if os.path.isdir('/opt/eclipse/kura/siblings/' + p)) if os.path.isdir('/opt/eclipse/kura/siblings') else []
r['agent_active'] = out('systemctl', 'is-active', 'kura-management-agent-v2.service').strip() if installed['A'] else None
if installed['A']:
    r['agent_unit'] = out('systemctl', 'show', 'kura-management-agent-v2.service', '-p', 'ActiveState', '-p', 'SubState', '-p', 'Result', '-p', 'NRestarts', '--value').split()
    r['agent_journal_tail'] = out('journalctl', '--no-pager', '-o', 'cat', '-u', 'kura-management-agent-v2.service', '-n', '4').strip().splitlines()[-4:]
r['kura_active'] = out('systemctl', 'is-active', 'kura').strip() if installed['C'] else None
r['nft_lines'] = len(out('nft', 'list', 'ruleset').splitlines())
r['iptables_lines'] = len(out('iptables', '-S').splitlines())
klog = open('/var/log/kura.log', encoding='utf-8', errors='replace').read() if os.path.exists('/var/log/kura.log') else ''
r['kura_log'] = {'incomplete_firewall_response': klog.count('Incomplete firewall publication response'),
                 'failed_apply_firewall': klog.count('Failed to apply firewall configuration'),
                 'failed_nat': klog.count('Failed to replace all NAT rules'), 'error_lines': len(re.findall(r'\] ERROR ', klog))}
probes, not_active = {}, {}
if installed['C'] and interrupted_role not in ('C', 'D', 'N'):   # an unpacked Core or a half-configured Deployment or Networking holds Kura back: no HTTPS
    s = Session()
    for attempt in range(6):
        try:
            login(s)
            break
        except AssertionError as error:                   # the console identity was reset by a Core purge: admin/admin once more
            if '401' not in str(error) or attempt == 5:
                raise
            if os.path.exists(OUT + '/fixture-password'):
                os.replace(OUT + '/fixture-password', OUT + '/fixture-password.before-core-purge')
            s = Session()
            print('the fixture password was refused; the console identity was reset, logging in as admin/admin again')
        except AssertionError as error:
            if 'pinned' not in str(error) or attempt == 5:
                raise
            # the HTTPS listener presented another certificate after the first probe: pin it again, new session
            time.sleep(5)
            repin()
            s = Session()
            print('HTTPS certificate changed after the first probe; pinned again (%d)' % (attempt + 1))
    st, inv, raw = s.call('GET', '/services/inventory/v1/bundles')
    assert st == 200, (st, raw)
    bundles = {b['name']: b['state'] for b in inv['bundles']}
    r['bundles'] = len(bundles)
    r['resolved_bundles'] = sorted(n for n, state in bundles.items() if state in ('INSTALLED', 'RESOLVED'))
    for role in 'NGDW':
        names = []
        for jar in sorted(glob.glob('/opt/eclipse/kura/siblings/%s/*/*.jar' % ROLES[role][1])):
            try:
                with zipfile.ZipFile(jar) as z:
                    manifest = z.read('META-INF/MANIFEST.MF').decode('utf-8', 'replace').replace('\r\n ', '')
                names.append(re.search(r'Bundle-SymbolicName: ([^;\r\n]+)', manifest).group(1).strip())
            except (KeyError, AttributeError, zipfile.BadZipFile):
                continue
        if installed[role] and role != interrupted_role:
            states = {n: bundles.get(n, 'ABSENT') for n in names}
            not_active[role] = {n: state for n, state in states.items() if state not in ('ACTIVE', 'STARTING')}
            r.setdefault('sibling_bundle_count', {})[role] = len(names)
        elif not installed[role]:
            r.setdefault('bundles_of_absent_components', {})[role] = [n for n in names if n in bundles]
        else:
            # the interrupted package is installed but not configured: Kura is up and defers its bundles (they sit in
            # the framework's inventory without being started) or holds Kura back altogether - recorded, not judged
            r.setdefault('interrupted_bundles', {})[role] = {n: bundles.get(n, 'ABSENT') for n in names}
    for role, path in PROBE.items():
        if role == interrupted_role:
            continue
        if role == 'G':
            c = http.client.HTTPSConnection('127.0.0.1', 443, context=ctx, timeout=60)
            c.connect()
            c.request('GET', '/', headers={'Accept': 'text/html'})
            probes[role] = c.getresponse().status
            c.close()
        else:
            probes[role], _, _ = s.call('GET', path)
    r['probes'] = probes
r['sibling_bundles_not_active'] = not_active
files = {'C': 'core', 'A': 'agent', 'N': 'networking', 'G': 'gwt', 'D': 'deployment', 'W': 'wires'}
r['versions'] = {role: out('dpkg-query', '-W', '-f=${Version}', ROLES[role][0]).strip() for role in ORDER if installed[role]}
if os.path.exists(OUT + '/upgraded') or any(os.path.exists(OUT + '/upgraded-' + f) for f in files.values()):
    for role in ORDER:                                      # a package must be at its successor's version once its upgrade was resumed
        if installed[role] and (os.path.exists(OUT + '/upgraded') or os.path.exists(OUT + '/upgraded-%s' % files[role])):
            want_version = out('dpkg-deb', '-f', OUT + '/succ-%s.deb' % files[role], 'Version').strip()
            if r['versions'][role] != want_version:
                bad.append('%s version %s, successor %s' % (role, r['versions'][role], want_version))
bad = []
want = ''.join(c for c in ORDER if c in expect)
if r['installed'] != want:
    bad.append('installed set %s, expected %s' % (r['installed'], want))
if interrupted_role:
    bad.extend([] if r['audit'] else ['dpkg audit empty: the interrupted package is not named'])
    if r['status'].get(interrupted_role) not in (('unpacked',) if interrupted_role in ('C', 'A') else ('half-configured',)):
        bad.append('%s status %s, expected %s' % (interrupted_role, r['status'].get(interrupted_role), 'unpacked' if interrupted_role in ('C', 'A') else 'half-configured'))
    if not any(x in r['audit'] for x in (ROLES[interrupted_role][0],)):
        bad.append('audit does not name %s' % ROLES[interrupted_role][0])
elif r['audit']:
    bad.append('dpkg audit not empty')
if 'A' in want and r['agent_active'] not in (('active', 'activating') if ('C' not in want or interrupted_role in ('C', 'D', 'N')) else ('active',)) and interrupted_role != 'A':
    bad.append('agent %s' % r['agent_active'])     # without Kura the agent keeps (re)trying its peer: activating is its resting state
if 'C' in want:
    if r['kura_active'] != 'active' and interrupted_role not in ('C', 'D', 'N'):
        bad.append('kura %s' % r['kura_active'])
    for role, states in not_active.items():
        if states:
            bad.append('%s bundles not active: %s' % (role, states))
    for role, st in probes.items():
        if installed[role] and st != 200 and role != interrupted_role and not (role == 'G' and st == 302):     # the GWT host page answers 302 to its login page; the interrupted package's entry is not there by design
            bad.append('%s probe %s' % (role, st))
        if not installed[role] and st != 404:
            bad.append('%s absent but probe %s' % (role, st))
    for role, names in r.get('bundles_of_absent_components', {}).items():
        if names:
            bad.append('bundles of absent %s present: %s' % (role, names))
    for role in 'NGDW':
        if interrupted_role == 'C' and installed[role]:
            continue                # an unpacked Core parks the addon trees until it is configured (R362)
        if installed[role] != (ROLES[role][1] in r['sibling_dirs']):
            bad.append('%s sibling directory %s' % (role, 'missing' if installed[role] else 'present'))
json.dump(r, open(OUT + '/read-%s.json' % label, 'w'), indent=1, sort_keys=True)
summary = {k: r[k] for k in ('label', 'expect', 'installed', 'root', 'kura_active', 'agent_active', 'nft_lines', 'iptables_lines', 'kura_log')}
summary.update({'versions': r['versions'], 'agent_unit': r.get('agent_unit'), 'agent_journal_tail': r.get('agent_journal_tail'), 'probes': r.get('probes'), 'not_active': not_active, 'resolved': len(r.get('resolved_bundles', [])), 'bundles': r.get('bundles'), 'sibling_bundles': r.get('sibling_bundle_count')})
print('R376 ' + json.dumps(summary, sort_keys=True))
print('VERDICT ' + ('PASS' if not bad else 'FAIL ' + '; '.join(bad)))

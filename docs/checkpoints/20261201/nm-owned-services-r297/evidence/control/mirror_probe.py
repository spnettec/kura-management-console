"""Read the Agent-confirmed network configuration through the formal REST entry of the owned Main."""
import hashlib, json, re, ssl, subprocess, sys, urllib.request
cert = subprocess.run(['openssl', 's_client', '-connect', '127.0.0.1:443', '-showcerts'], input=b'', capture_output=True).stdout
pem = re.search(rb'-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----', cert, re.S).group(0) + b'\n'
public = subprocess.run(['openssl', 'x509', '-pubkey', '-noout'], input=pem, capture_output=True).stdout
der = subprocess.run(['openssl', 'pkey', '-pubin', '-outform', 'DER'], input=public, capture_output=True).stdout
pin = hashlib.sha256(der).digest()
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
import http.cookiejar
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()), urllib.request.HTTPSHandler(context=ctx))
def call(path, data=None, token=None):
    req = urllib.request.Request('https://127.0.0.1' + path, data=None if data is None else json.dumps(data).encode(), method='GET' if data is None else 'POST')
    if token: req.add_header('X-XSRF-Token', token)
    if data is not None: req.add_header('Content-Type', 'application/json')
    with opener.open(req, timeout=30) as r:
        return r.status, r.read()
pw = open("/srv/yofc-r297/fixture-password").read().strip() if __import__("os").path.exists("/srv/yofc-r297/fixture-password") else "admin"
status, body = call('/services/session/v1/login/password', {"username": "admin", "password": pw}); print('login', status, body[:120])
status, body = call('/services/session/v1/xsrfToken'); token = json.loads(body)['xsrfToken']
status, body = call('/services/configuration/v2/configurableComponents/configurations', token=token)
print('confirmed GET', status, len(body)); open('/srv/yofc-r297/probe-confirmed.json', 'wb').write(body)
d = json.loads(body); props = None
for row in (d.get('configs') if isinstance(d, dict) else d):
    if row.get('pid') == 'org.eclipse.kura.net.admin.NetworkConfigurationService': props = row.get('properties')
print('pids', len(d.get('configs') if isinstance(d, dict) else d))
print('total keys', len(props or {}), 'dhcp keys', [k for k in (props or {}) if 'dhcpServer4.enabled' in k or 'dhcpServer4.range' in k][:6], 'interfaces', (props or {}).get('net.interfaces'))

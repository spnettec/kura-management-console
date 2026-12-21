#!/usr/bin/env python3
"""Create/update a read-only join directory. Keep the original client CA offline."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from urllib.parse import urlsplit

parser = argparse.ArgumentParser(description=__doc__)
for flag in ['origin', 'endpoint', 'server-ca', 'server-cert', 'agent', 'logs', 'directory']:
    parser.add_argument('--' + flag, required=True)
args = parser.parse_args()
os.umask(0o077)
root = Path(args.directory).resolve()
root.mkdir(mode=0o700, exist_ok=True)


def openssl(*argv, data=None):
    return subprocess.run(['openssl', *argv], input=data, check=True, stdout=subprocess.PIPE).stdout


for url in (args.origin, args.endpoint):
    target = urlsplit(url)
    if target.scheme != 'https' or not target.hostname or target.username or target.password or target.path or target.query or target.fragment:
        parser.error('Use an HTTPS origin without credentials, path or query')
    flag = '-verify_ip' if ':' in target.hostname or target.hostname.replace('.', '').isdigit() else '-verify_hostname'
    openssl('verify', '-purpose', 'sslserver', flag, target.hostname, '-CAfile', args.server_ca, args.server_cert)

pub = openssl('x509', '-in', args.server_cert, '-pubkey', '-noout')
pin = hashlib.sha256(openssl('pkey', '-pubin', '-outform', 'der', data=pub)).digest()
release = dict(origin=args.origin, endpoint=args.endpoint, pin=base64.b64encode(pin).decode())
if not (root / 'issuer.pem').exists():
    if (root / 'issuer.key').exists() or (root / 'release.json').exists():
        parser.error('Preserve or recover the original online issuer')
    openssl('req', '-x509', '-newkey', 'ec', '-pkeyopt', 'ec_paramgen_curve:prime256v1', '-nodes',
            '-keyout', root / 'issuer.key', '-out', root / 'issuer.pem', '-days', '3650',
            '-subj', '/CN=YOFC online gateway issuer', '-addext', 'basicConstraints=critical,CA:TRUE,pathlen:0',
            '-addext', 'keyUsage=critical,keyCertSign,cRLSign', '-addext', 'extendedKeyUsage=clientAuth')
if openssl('x509','-in',root/'issuer.pem','-pubkey','-noout') != openssl('pkey','-in',root/'issuer.key','-pubout'):
    parser.error('Issuer key mismatch')
with tempfile.TemporaryDirectory(dir=root) as folder:
    stage = Path(folder)
    shutil.copyfile(args.server_ca, stage / 'server-ca.pem')
    for name, path, expected in [('agent', args.agent, 'kura-management-agent'), ('logs', args.logs, 'kura-management-agent-logs')]:
        dest = stage / (name + '.deb')
        shutil.copyfile(path, dest)
        def field(title):
            return subprocess.check_output(['dpkg-deb', '-f', dest, title], text=True).strip()
        if field('Package') != expected:
            parser.error('Unexpected package')
        if name == 'agent':
            release.update(version=field('Version'), architecture=field('Architecture'))
        if field('Architecture') != release['architecture']:
            parser.error('Mismatched architecture')
        release[name] = hashlib.sha256(dest.read_bytes()).hexdigest()
    for file in stage.iterdir():
        file.replace(root / file.name)
    (stage / 'release.json').write_text(json.dumps(release, indent=2))
    (stage / 'release.json').replace(root / 'release.json')
print('Ready:', root, release['version'], release['architecture'])

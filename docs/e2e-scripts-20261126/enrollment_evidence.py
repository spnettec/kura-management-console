"""Verify the public evidence linking a gateway CSR, client leaf and binding."""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import ssl
import subprocess
import sys
import time
import uuid


def openssl(*args, data=None):
    return subprocess.run(['openssl', *args], input=data, capture_output=True, check=True).stdout


def csr_identity(work, gateway):
    text = (work / 'gateway.csr').read_bytes().strip()
    if not re.fullmatch(rb'-----BEGIN CERTIFICATE REQUEST-----\s+[A-Za-z0-9+/=\s]+-----END CERTIFICATE REQUEST-----', text):
        raise ValueError('expected exactly one public CSR')
    # Some OpenSSL versions report a bad self-signature on stderr with exit status 0.
    proof = subprocess.run(['openssl', 'req', '-verify', '-noout'], input=text, capture_output=True, check=True)
    if b'verify OK' not in proof.stderr + proof.stdout:
        raise ValueError('CSR self-signature did not verify')
    subject = openssl('req', '-noout', '-subject', '-nameopt', 'RFC2253', data=text).decode().strip()
    if subject.partition('=')[2].strip() != 'CN=' + gateway:
        raise ValueError('CSR subject does not identify the gateway')
    public_key = openssl('req', '-noout', '-pubkey', data=text)
    request = (work / 'request-id').read_text().strip()
    if str(uuid.UUID(request)) != request:
        raise ValueError('invalid Kura CSR request ID')
    return request, openssl('pkey', '-pubin', '-outform', 'DER', data=public_key)


def leaf_identity(work, gateway, issuer, at_time=None):
    request, key = csr_identity(work, gateway)
    leaf = work / 'leaf.pem'
    if not re.fullmatch(rb'-----BEGIN CERTIFICATE-----\s+[A-Za-z0-9+/=\s]+-----END CERTIFICATE-----', leaf.read_bytes().strip()):
        raise ValueError('expected one public client certificate')
    args = ('-attime', str(at_time)) if at_time is not None else ()
    openssl('verify', *args, '-purpose', 'sslclient', '-CAfile', str(issuer), str(leaf))
    public_key = openssl('x509', '-in', str(leaf), '-pubkey', '-noout')
    if openssl('pkey', '-pubin', '-outform', 'DER', data=public_key) != key:
        raise ValueError('leaf public key differs from the Kura CSR')
    subject = openssl('x509', '-in', str(leaf), '-noout', '-subject', '-nameopt', 'RFC2253').decode().strip()
    constraints = openssl('x509', '-in', str(leaf), '-noout', '-ext', 'basicConstraints')
    if subject.partition('=')[2].strip() != 'CN=' + gateway or b'CA:FALSE' not in constraints:
        raise ValueError('expected a client leaf for the gateway')
    certificate = hashlib.sha256(openssl('x509', '-in', str(leaf), '-outform', 'DER')).hexdigest()
    return request, hashlib.sha256(key).hexdigest(), certificate


def trust_hash(path):
    # The Kura backend orders trust anchors by their DER digest and writes canonical PEM.
    pem = path.read_text(encoding='ascii')
    pattern = r'-----BEGIN CERTIFICATE-----[A-Za-z0-9+/=\s]+?-----END CERTIFICATE-----'
    blocks = re.findall(pattern, pem)
    if not blocks or re.sub(pattern, '', pem).strip():
        raise ValueError('expected a public CA bundle')
    anchors = sorted((ssl.PEM_cert_to_DER_cert(block) for block in blocks),
                     key=lambda der: hashlib.sha256(der).digest())
    return hashlib.sha256(''.join(ssl.DER_cert_to_PEM_cert(der) for der in anchors).encode('ascii')).hexdigest()


def staged_digest(raw, work, gateway, issuer, request, spki, cert, endpoint=None):
    if len(raw) > 4096:
        raise ValueError('oversized public stage manifest')
    manifest = json.loads(raw)
    if not isinstance(manifest, dict):
        raise ValueError('expected a public stage manifest object')
    expected_endpoint = manifest.get('endpoint') if endpoint is None else endpoint
    if not isinstance(expected_endpoint, str) or not expected_endpoint.startswith('https://'):
        raise ValueError('expected a management HTTPS endpoint')
    expiry = openssl('x509', '-in', str(work/'leaf.pem'), '-noout', '-enddate').decode('ascii').strip()
    utc = datetime.fromtimestamp(ssl.cert_time_to_seconds(expiry.removeprefix('notAfter=')), timezone.utc)
    expected = dict(schema='yofc.kura.remote.certificates.v1', requestId=request, gatewayId=gateway,
                    endpoint=expected_endpoint, publicKeySha256=spki, clientCertificateSha256=cert,
                    issuerCaSha256=trust_hash(issuer), consoleCaSha256=trust_hash(issuer.with_name('server-ca.pem')),
                    notAfter=utc.strftime('%Y-%m-%dT%H:%M:%SZ'))
    if manifest != expected:
        raise ValueError('public stage manifest differs from the selected identity, endpoint or trust anchors')
    return hashlib.sha256(raw).hexdigest()


def verify_enrollment(work, gateway, issuer, at_time=None, *, require_stage=False):
    request, spki, cert = leaf_identity(work, gateway, issuer, at_time)
    registration = json.loads((work / 'registration.json').read_text())
    record = registration['receipt']
    if (registration['registerStatus'] != 201 or registration['readStatus'] != 200 or
            registration['onlineBeforeBind'] is not False or record['id'] != gateway or
            record['bindingGeneration'] != 1 or record['certificateSha256'] != cert):
        raise ValueError('center registration differs from the CSR identity')
    binding = (work / 'bind.txt').read_text().strip()
    stage = work / 'staged-manifest.json'
    stage_hash = (staged_digest(stage.read_bytes(), work, gateway, issuer, request, spki, cert)
                  if require_stage or stage.exists() else r'[a-f0-9]{64}')
    expected = (r'Identity accepted locally \(request / staged material SHA256 / client certificate SHA256\)'
                + r'\s*·\s*' + re.escape(request) + r'\s*·\s*' + stage_hash + r'\s*·\s*' + cert)
    if not re.fullmatch(expected, binding):
        raise ValueError('GWT binding receipt differs from the original request or leaf')
    return request, spki, cert


def check_cohort(run, gateways, steps):
    errors = []
    seen_requests, seen_keys, seen_certs = set(), set(), set()
    for gateway in gateways:
        work = run / 'gw' / gateway
        try:
            checked = json.loads((work / 'enrollment.json').read_text())
            when = checked['verifiedAt']
            if type(when) is not int or not (0 < when <= time.time() + 300):
                raise ValueError('invalid verification time')
            request, spki, cert = verify_enrollment(work, gateway, run / 'pki/client-ca.pem', when, require_stage=True)
            if checked != dict(verifiedAt=when, gateway=gateway, requestId=request, spkiSha256=spki, certificateSha256=cert):
                raise ValueError('evidence differs from recorded enrollment')
            rows = [row for row in steps if len(row) == 4 and row[1:3] == ['OK', 'enroll-' + gateway]]
            if len(rows) != 1 or rows[0][3] != 'Kura CSR ' + request + ' · ' + (work/'bind.txt').read_text().strip():
                raise ValueError('missing unique enrollment step for the original CSR')
            final = json.loads((work / 'online.json').read_text())
            if (final.get('id') != gateway or final.get('certificateSha256') != cert or
                    final.get('bindingGeneration') != 1 or final.get('online') is not True or
                    final.get('kuraAvailable') is not True):
                raise ValueError('center did not observe the bound certificate online with Kura')
            if request in seen_requests or spki in seen_keys or cert in seen_certs:
                raise ValueError('another gateway used the same request, key or leaf')
            seen_requests.add(request)
            seen_keys.add(spki)
            seen_certs.add(cert)
        except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
            errors.append(f'{gateway}: {error}')
    return errors


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('csr','leaf','stage','binding','cohort'))
    parser.add_argument('work', type=Path)
    parser.add_argument('gateway', nargs='?')
    parser.add_argument('issuer', type=Path, nargs='?')
    parser.add_argument('--endpoint')
    args = parser.parse_args()
    if args.phase == 'cohort':
        from gateway_status import GATEWAYS
        steps = [line.split('\t', 3) for line in (args.work / 'steps.tsv').read_text().splitlines()]
        errors = check_cohort(args.work, GATEWAYS, steps)
        if errors:
            raise SystemExit('\n'.join(errors))
    elif not args.gateway:
        parser.error('expected a gateway identifier')
    elif args.phase == 'csr':
        csr_identity(args.work, args.gateway)
    else:
        if not args.issuer:
            parser.error('expected an issuer CA')
        if args.phase == 'binding':
            request, spki, cert = verify_enrollment(args.work, args.gateway, args.issuer, require_stage=True)
        else:
            request, spki, cert = leaf_identity(args.work, args.gateway, args.issuer)
        if args.phase == 'stage':
            if not args.endpoint:
                parser.error('expected the selected management endpoint')
            encoded = sys.stdin.buffer.read(8193)
            if len(encoded) > 8192:
                raise ValueError('oversized encoded stage manifest')
            raw = base64.b64decode(encoded.strip(), validate=True)
            staged_digest(raw, args.work, args.gateway, args.issuer, request, spki, cert, args.endpoint)
            with (args.work / 'staged-manifest.json').open('xb') as out:
                out.write(raw)
        if args.phase == 'binding':
            with (args.work / 'enrollment.json').open('x') as out:
                json.dump(dict(verifiedAt=int(time.time()), gateway=args.gateway, requestId=request,
                               spkiSha256=spki, certificateSha256=cert), out, indent=2)
                out.write('\n')
        print(request, spki, cert)

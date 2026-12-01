import hashlib, io, json, os, ssl, subprocess, tarfile
from pathlib import Path
os.umask(0o077)
test = Path('/var/tmp/r76')
public = Path('.management-restart-20261201/legacy-bundle-r76/evidence')
slot = test/'backend'/(test/'id').read_text().strip()
payload = {'ca.pem':(public/'issuer.pem').read_bytes(),'agent.pem':(public/'signed.pem').read_bytes(),
           'agent.key':subprocess.check_output(['openssl','pkey','-inform','DER','-in',slot/'private.pk8'])}
def digest(name):
    return hashlib.sha256(ssl.PEM_cert_to_DER_cert(payload[name].decode())).hexdigest()
payload['manifest.json'] = json.dumps(dict(schemaVersion=1,purpose='identity',gatewayId='r76-history',
    endpoint='https://localhost:22675',caFingerprint=digest('ca.pem'),certificateFingerprint=digest('agent.pem'))).encode()
with tarfile.open('/etc/kura-management-agent/legacy-identity.tar','x',format=tarfile.USTAR_FORMAT) as archive:
    for name,data in payload.items():
        entry = tarfile.TarInfo(name)
        entry.size = len(data)
        archive.addfile(entry,io.BytesIO(data))

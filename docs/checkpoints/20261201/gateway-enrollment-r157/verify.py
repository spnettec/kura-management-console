"""Cold-read the public enrollment receipts captured in R157."""
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[2] / 'e2e-scripts-20261126'))
from enrollment_evidence import leaf_identity

stages = {gw: (request, staged, leaf) for gw, request, staged, leaf in
          (line.split() for line in (here / 'fresh-stage.tsv').read_text().splitlines())}
keys, requests, certs = set(), set(), set()
for i in range(1, 5):
    gateway = f'yofc-r157-gw-{i}'
    work = here / 'public' / gateway
    verified_at = int((here / 'verified-at.txt').read_text())
    request, spki, fingerprint = leaf_identity(work, gateway, here / 'public/issuer.pem', verified_at)
    assert (request, fingerprint) == (stages[gateway][0], stages[gateway][2])
    receipt = json.loads((work / 'registration.json').read_text())
    assert receipt == dict(registerStatus=201, readStatus=200, onlineBeforeBind=False, receipt=dict(
        id=gateway, bindingGeneration=1, certificateSha256=fingerprint))
    assert spki not in keys and request not in requests and fingerprint not in certs
    keys.add(spki)
    requests.add(request)
    certs.add(fingerprint)
    print(gateway, request, spki, fingerprint, sep='\t')

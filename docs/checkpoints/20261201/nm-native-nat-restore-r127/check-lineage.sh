#!/bin/bash
set -euo pipefail
umask 077
cd /srv/yofc-r124
bash r127/retained-identities.sh "$1" "$2"
python3 -B - "$1" <<'PY'
from pathlib import Path
import hashlib
import json
import sys

ledger=Path('/var/lib/kura-management-nm-writer/firewall/boot-restore')
old='a26951b2-b66c-4753-a230-3ee617ec857a'
updated='515316bc-d3aa-4f51-bba4-055ae6dc15cb'
current=sys.argv[1]
assert len({old,updated,current})==3
old_sha='bb47e841625b59d685a90b2b4989e3ed36c106724f60d7e4669070836d823a80'
first_sha='27a6b0cbc4fcbd3eee36169bfb9e6b2848d2191e35a08be31fc10ee726ef7c3a'
original_lease='867928ecd8709bfeceafb0ecb07a76b30a00db27f8e80cfbf83757bbb829a5bf'
original_nat='516d6f24acb8aedc9a3e72cb32435705801498805cdf3728d1a4501018025597'
for boot,version,digest in [(old,3,old_sha),(updated,4,first_sha),(current,4,None)]:
    raw=(ledger/f'{boot}.receipt.json').read_bytes()
    sha=hashlib.sha256(raw).hexdigest()
    assert digest is None or sha==digest
    doc=json.loads(raw)
    intent=doc['intent']
    assert intent['bootId']==boot and intent['schemaVersion']==version
    assert intent['scope']['ownerLeaseSha256']==original_lease
    assert doc['nativeReadback']['kernelGeneration']==intent['imported']['expectedGeneration']+1
    candidate=intent['imported'].get('automaticNat')
    if version==4:
        assert candidate is not None and candidate['receiptSha256']==original_nat
        assert candidate['operationId']=='a5fb502d-13d2-4c91-a2b0-0eb362bce589'
    else:
        assert candidate is None
    print('Boot receipt',boot,'schema',version,'SHA-256',sha,'bound automatic NAT',candidate is not None,flush=True)
assert (ledger/f'{current}.rebind.json').is_file()
PY

"""Check the committed rewrap receipts without opening either gateway."""
from pathlib import Path
import csv
import json
import re

base=Path(__file__).resolve().parent
old,scene=base/'r213',base/'r214'

def json_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.startswith('{')]

def exits(folder,cases):
    with (folder/'exit-codes.tsv').open() as source:
        codes=dict(csv.reader(source,delimiter='\t'))
    assert all(codes[name]=='0' for name in cases)
    return codes

exits(old, ('original-publication-read','original-parked','focused-linux-tests','publication-regression',
            'build-support','core-reactor','core-deb'))
exits(scene, ('seed-two-providers','inactive-main-denial','original-preparation-publish','provider-rewrap',
              'plaintext-refusal-proof','two-providers-after','encrypted-original-read','third-key-publication',
              'third-key-main-ready','third-key-provider-confirmed','third-key-snapshot-rewrap','third-key-provider-business',
              'installed-payloads','legal-main','park','cold-originals','preservation'))
a,b,source=json_rows(old/'original-publication-read.log')
assert a['state']=='INTAKE' and b['state']=='NOT_FOUND' and source['ringSha256'] is None
denial=json_rows(scene/'inactive-main-denial.log')
assert denial[0]['error']=='CORE_NOT_ACTIVE'
assert denial[1]['admission']['state']=='NOT_ADMITTED' and denial[1]['native']['state']=='NOT_FOUND'
prep0=json_rows(scene/'prepare-key-and-backup.log')[0]['generation']
opts=json_rows(scene/'third-key-publication.log')
prep1=next(row for row in opts if row.get('action')=='generation-prepare')['generation']
assert len(prep0['keySha256s'])==2 and len(prep1['keySha256s'])==3
assert prep1['keySha256s'][:2]==prep0['keySha256s']
pub0=next(row for row in json_rows(scene/'original-preparation-publish.log') if row['action']=='generation-publish')
pub1=next(row for row in opts if row.get('action')=='generation-publish')

def both(name):
    applied,read=json_rows(scene/name)
    assert applied==read and applied['state']=='SUCCEEDED' and applied['changed']
    return applied

store0=both('provider-rewrap.log')
store1=both('third-key-provider-confirmed.log')
snap=both('third-key-snapshot-rewrap.log')
assert store0['publicationId']==pub0['operationId']
assert store1['publicationId']==snap['publicationId']==pub1['operationId']
assert store0['currentSha256']==store1['originalSha256']
original=json_rows(scene/'encrypted-original-read.log')[0]
assert str(original['id'])==str(snap['snapshotId']) and original['sha256']==snap['originalSha256']
assert json_rows(scene/'plaintext-refusal-proof.log')[0]['read']=='NOT_FOUND'
pub_text=(base/'README.md').read_text()
assert all(n['operationId'] in pub_text for n in (pub0,pub1,store0,store1,snap))
before=(scene/'seed-two-providers.log').read_text()
final=(scene/'third-key-provider-business.log').read_text()
key_pattern=r'^[a-f0-9]{64}$'
keys=re.findall(key_pattern,before,re.M)
assert len(keys)==2 and keys[0]!=keys[1] and keys==re.findall(key_pattern,final,re.M)
pair=r'^[a-f0-9]{64}  /opt/eclipse/kura/data/provider-r214-[ab]\.p12$'
assert re.findall(pair,before,re.M)==re.findall(pair,final,re.M)
cold=(scene/'cold-originals.log').read_text().splitlines()
assert len(cold)==24 and all(line in (scene/'final-originals-after-format-switch.log').read_text() for line in cold)
for receipt in (store0,store1,snap):
    assert any(line.startswith(receipt['originalSha256']) and line.endswith('/original.save') for line in cold)
assert (scene/'protected-before.txt').read_bytes()==(scene/'protected-after.txt').read_bytes()
assert (scene/'installed-payloads.log').read_text().count('PAYLOAD\t')==265
assert 'exited 0 false 130' in (scene/'parked-state.log').read_text()
print('Verified 3 key digests, 2 persistent providers, 3 rewrap receipts, 24 cold originals, and 265 payloads.')

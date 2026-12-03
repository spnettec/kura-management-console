"""Verify archived R211/R212 acceptance evidence without starting any fixture."""
import csv
import json
from pathlib import Path

root=Path(__file__).resolve().parent
a,b=root/'r211',root/'r212'

def exits(folder, labels):
    with (folder/'exit-codes.tsv').open() as source:
        codes=dict(csv.reader(source,delimiter='\t'))
    for label in labels:
        assert codes[label]=='0',label
    return codes

def metrics(path):
    return [json.loads(line.split('\t',1)[1])['metrics']
            for line in path.read_text().splitlines() if '\t' in line]

old=exits(a, ('create','install','download','approve','dispatch-once','capture','purge',
             'cold-at-absent-package','read-while-absent','reinstall-original','original-terminal',
             'original-readonly-get','official-successor-package','drift-safe-park'))
assert old['successor-package-path-confirmed']=='1'
assert metrics(a/'original-get-wire.log')[0]['response.code']==404
assert 'actual dpkg purge=0' in (a/'purge.log').read_text()
assert 'Configuration=persisted-deployment-absent' in (a/'read-while-absent.log').read_text()
assert 'No successor install record.' in (a/'root-drift.log').read_text()
assert 'actual-root=1048696:12994184' in (a/'root-drift.log').read_text()
assert 'verify JOB=21192160898842' in (a/'original-terminal.log').read_text()
assert (a/'broker-terminal.log').read_text().count("Received PUBLISH from r211-pub-install")==1
assert 'Sending PUBLISH to r211-sub-install-' in (a/'broker-terminal.log').read_text()
assert all('exited 0 false' in row for row in (a/'drift-parked.log').read_text().splitlines())

exits(b, ('create','install','download','approve','dispatch-once','initial-originals',
          'unverified-get','main-restart-for-original-verifier','original-verifier',
          'verified-get','wrong-job-get','installed-payloads','result-proof','parked',
          'cold-originals','preservation'))
pending=metrics(b/'lookup-unverified-wire.log')[0]
complete=metrics(b/'lookup-verified-wire.log')[0]
wrong=metrics(b/'lookup-wrong-job-wire.log')[0]
assert pending['response.code']==complete['response.code']==200 and wrong['response.code']==404
assert pending['job.id']==complete['job.id']==21238133765695
assert (pending['dp.install.status'],complete['dp.install.status'])==('UNKNOWN','COMPLETED')
notice=[msg for msg in metrics(b/'install-wire-final.log') if msg.get('dp.install.status')]
assert len(notice)==1 and notice[0]['dp.install.status']=='COMPLETED'
assert notice[0]['job.id']==complete['job.id']
assert (b/'broker-terminal.log').read_text().count("Received PUBLISH from r212-pub-install")==1
assert (b/'broker-terminal.log').read_text().count("Sending PUBLISH to r212-sub-install-")==1
assert (b/'installed-payloads.log').read_text().count('PAYLOAD\t')==273
commit,digest=(a/'successor-pin.tsv').read_text().strip().split('\t')
assert f'deployment\t{digest}\t{commit}' in (b/'stage.log').read_text()
assert (b/'cold-originals.log').read_text()==(b/'retained-digest-setup.log').read_text()
assert len((b/'cold-originals.log').read_text().splitlines())==16
assert (b/'protected-before.txt').read_bytes()==(b/'protected-after.txt').read_bytes()
print('R211/R212 verified: one verifier per job, 3 GET cases, 273 payloads, 16 cold originals.')

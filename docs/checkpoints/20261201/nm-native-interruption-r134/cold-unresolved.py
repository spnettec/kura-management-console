"""Read the old UNKNOWN while verifying the installed service restored the confirmed cold source."""
import grp,hashlib,json,os,subprocess,sys
from pathlib import Path
base=Path('/srv/yofc-r134')
root=Path('/var/lib/kura-management-nm-writer')
assert os.uname().nodename=='yofc-nm-native-interruption-r134-20261202'
boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
assert boot==sys.argv[1]
out=base/'evidence/r134-interrupt'
old=json.loads((out/'unresolved.json').read_bytes())
pending=old['original']
prior=pending['physicalEpoch']['bootId']
op=(base/'operation.id').read_text().strip()
parent=json.loads((base/'prepare.raw').read_bytes())['result']
assert op==parent['operationId']==pending['operationId'] and prior!=boot
fw=root/'firewall'
def record(when,kind):return fw/f'retired-inverse-{when}-{kind}.json'
def identity(path):
    m=path.stat()
    return [m.st_dev,m.st_ino,hashlib.sha256(path.read_bytes()).hexdigest()]
def run(*args):
    r=subprocess.run(['/usr/bin/yofc-management-agent',*args],group=grp.getgrnam('kura-management').gr_gid,
         input=json.dumps({'confirmationToken':parent['confirmationToken']}).encode(),capture_output=True,timeout=120)
    assert r.returncode==0,(args[0],r.stderr.decode()[:200])
    return json.loads(r.stdout)
def probe():
    assert run('native-nm-startup',op,'retired-inverse-original')==pending
    assert identity(record(prior,'issued'))==old['issuedIdentity'] and not record(prior,'receipt').exists()
    assert not record(boot,'issued').exists() and not record(boot,'receipt').exists()
    review=run('native-nm-startup',op,'retired-inverse-review')
    assert review['physicalEpoch']['bootId']==boot and review['expectedGeneration']==old['generation']
    assert review['ruleAndPolicyCommands']==120 and review['operationId']==op
    return review
review=probe()
pointer=fw/'boot-restore'/f'{boot}.receipt.json'
base_receipt=identity(pointer)
restore=run('native-nm-firewall-boot','restore')
assert restore.get('bootId')==boot and restore.get('state')=='ALREADY_REBOUND',restore
assert probe()==review and base_receipt==identity(pointer)
result={'operationId':op,'oldUnknownBoot':prior,'oldState':pending['state'],'currentBoot':boot,
        'originalIssuedIdentity':old['issuedIdentity'],'oldCompletionPresent':False,'newInverseIssued':False,
        'confirmedRestorationState':restore['state'],'confirmedBootReceipt':base_receipt,
        'newKernelGeneration':review['expectedGeneration'],'reviewRuleCommands':review['ruleAndPolicyCommands'],
        'currentWireSha256':review['wireSha256'],'repeatRestoreChangedSource':False}
print(json.dumps(result,sort_keys=True))

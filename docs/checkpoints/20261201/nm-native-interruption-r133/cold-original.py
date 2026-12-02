from pathlib import Path
import grp, hashlib, json, os, subprocess, sys
base=Path('/srv/yofc-r133')
root=Path('/var/lib/kura-management-nm-writer')
assert os.uname().nodename=='yofc-nm-native-interruption-r133-20261202'
assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==sys.argv[1]
old=json.loads((base/'evidence/r133-interrupt/reconciled.json').read_bytes())
op=(base/'operation.id').read_text().strip()
approved=json.loads((base/'prepare.raw').read_bytes())['result']
assert approved['operationId']==op==old['receipt']['operationId']
assert old['receipt']['physicalEpoch']['bootId']!=sys.argv[1]
def run(*args):
    return subprocess.run(['/usr/bin/yofc-management-agent',*args],group=grp.getgrnam('kura-management').gr_gid,
        input=json.dumps({'confirmationToken':approved['confirmationToken']}).encode(),capture_output=True,timeout=120)
original=run('native-nm-startup',op,'retired-inverse-original')
assert original.returncode==0 and json.loads(original.stdout)==old['receipt']
denied=run('native-nm-startup',op,'retired-inverse-apply',old['receipt']['reviewSha256'])
assert denied.returncode==1 and b'OUTCOME_UNKNOWN' in denied.stderr and not denied.stdout
def evidence(path):
    stat=path.stat()
    return [stat.st_dev,stat.st_ino,hashlib.sha256(path.read_bytes()).hexdigest()]
prefix=root/'firewall'/('retired-inverse-'+sys.argv[1])
issued=Path(str(prefix)+'-issued.json')
receipt=Path(str(prefix)+'-receipt.json')
old_issued=root/'firewall'/('retired-inverse-'+old['receipt']['physicalEpoch']['bootId']+'-issued.json')
assert evidence(old_issued)==old['issuedIdentity']
files=evidence(issued),evidence(receipt)
result=json.loads(receipt.read_bytes())
assert result['physicalEpoch']['bootId']==sys.argv[1] and result['readback']==old['receipt']['readback']
assert result['operationId']==op and result['reviewSha256']==old['receipt']['reviewSha256']
assert result['issuedSha256']!=old['receipt']['issuedSha256']
r=run('native-nm-firewall-boot','restore')
assert r.returncode==0 and json.loads(r.stdout)==result
assert (evidence(issued),evidence(receipt))==files
print(json.dumps({'operationId':op,'originalBootId':old['receipt']['physicalEpoch']['bootId'],
    'oldApprovalCrossBootExit':denied.returncode,'oldIssuanceUnchanged':True,'currentReceipt':result,
    'repeatRestoreSameFiles':True},sort_keys=True))

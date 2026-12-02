"""Interrupt only the installed CLI process created by this test, in this fresh R133 guest."""
import grp
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

base=Path('/srv/yofc-r133')
root=Path('/var/lib/kura-management-nm-writer')
owner=root/'nm-ownership'
firewall=root/'firewall'
binary='/usr/bin/yofc-management-agent'
boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
assert os.uname().nodename=='yofc-nm-native-interruption-r133-20261202'
assert boot==sys.argv[1] and sys.argv[2]==f'{root.stat().st_dev}:{root.stat().st_ino}'
operation=(base/'operation.id').read_text().strip()
parent=json.loads((base/'prepare.raw').read_bytes())['result']
assert operation==parent['operationId'] and operation!='5721ad94-fcaa-44b6-98f9-001e6f173b94'
assert hashlib.sha256(Path(binary).read_bytes()).hexdigest()=='4e5876829cbc6903dd1bf003cf305ec1f6d8932d80ffcfc64e76966c0d823b66'
group=grp.getgrnam('kura-management').gr_gid
approval=json.dumps({'confirmationToken':parent['confirmationToken']}).encode()
command=[binary,'native-nm-startup',operation]
def call(*args):
    reply=subprocess.run(command+list(args),group=group,input=approval,capture_output=True,timeout=120)
    assert reply.returncode==0,(args[0],reply.returncode,reply.stderr.decode()[:300])
    return json.loads(reply.stdout)
def nft():
    data=json.loads(subprocess.check_output(['/usr/sbin/nft','-j','-a','-p','list','ruleset']))
    def normalize(v):
        if isinstance(v,list): return [normalize(x) for x in v]
        if isinstance(v,dict):
            if 'counter' in v and isinstance(v['counter'],dict):
                return {'counter':{k:(0 if k in ['bytes','packets'] else x) for k,x in v['counter'].items()}}
            return {k:normalize(x) for k,x in v.items()}
        return v
    return normalize(data)
def digest(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def identity(path):
    stat=path.stat()
    return [stat.st_dev,stat.st_ino,hashlib.sha256(path.read_bytes()).hexdigest()]
out=base/'evidence/r133-interrupt'
out.mkdir(mode=0o700)
def log(label,data):
    with (out/(label+'.json')).open('x') as f:
        json.dump(data,f,sort_keys=True)
    print(label,json.dumps(data,sort_keys=True),flush=True)
issued=firewall/f'retired-inverse-{boot}-issued.json'
receipt=firewall/f'retired-inverse-{boot}-receipt.json'
authorized=owner/'retired-inverse-approval.json'
protected=[owner/'retirement.json',owner/'transaction.json',owner/f'{operation}.lease.json',
           firewall/'imported-confirmed.json',root/'nm/nat-confirmed.json',firewall/'boot-restore'/f'{boot}.receipt.json']
anchors=[identity(path) for path in protected]
assert not any(p.exists() for p in (authorized,issued,receipt))
assert call('retired-inverse-original')['state']=='NO_APPROVAL'
review=call('retired-inverse-review')
sha=review.pop('reviewSha256')
assert sha==digest(review) and review['operationId']==operation and review['physicalEpoch']['bootId']==boot
initial=nft()
initial_sha=digest(initial)
wanted=json.loads((owner/f'{operation}.intent.json').read_bytes())['baseline']['nativeTransfer']
assert wanted['operationId']==operation
def by_chain(document):
    out={}
    for entry in document['nftables']:
        if 'rule' in entry:
            r=entry['rule']
            out.setdefault((r['family'],r['table'],r['chain']),[]).append(r)
    return out
def equivalent(old,new):
    return {k:v for k,v in old.items() if k!='handle'}=={k:v for k,v in new.items() if k!='handle'}
prior=by_chain(initial)
origin=by_chain(wanted['original'])
selections={tuple(g['chain'][key] for key in ('family','table','name')):set(g['original']) for g in wanted['rules']}
def check_after(doc):
    actual=by_chain(doc)
    assert actual.keys()==prior.keys()
    switched=fixed=0
    for key, before in prior.items():
        now=actual[key]
        assert len(before)==len(now)
        expected=origin.get(key,[])
        if expected: assert len(expected)==len(before)
        for i,(was,row) in enumerate(zip(before,now)):
            if expected and expected[i]['handle'] in selections.get(key,set()):
                assert equivalent(expected[i],row)
                switched+=1
            else:
                assert was==row
                fixed+=1
    assert switched==120 and fixed==45,(switched,fixed)
    return [switched,fixed]
prepared=call('retired-inverse-prepare',sha)
assert prepared['state']=='RETIRED_INVERSE_PREPARED' and initial_sha==digest(nft())
log('prepared',{'operation':operation,'boot':boot,'writerRoot':sys.argv[2],'reviewSha256':sha,
                'networkNamespace':review['physicalEpoch'],'originalGeneration':review['expectedGeneration'],
                'nftSha256':initial_sha,'protected':len(anchors)})
def interrupt(after_effect):
    label='after-kernel' if after_effect else 'before-issue'
    with (out/(label+'.stdout')).open('xb') as stdout,(out/(label+'.stderr')).open('xb') as stderr:
        proc=subprocess.Popen(command+['retired-inverse-apply',sha],group=group,stdin=subprocess.PIPE,stdout=stdout,stderr=stderr)
        fd=os.pidfd_open(proc.pid)
        try:
            assert Path(f'/proc/{proc.pid}/exe').resolve()==Path(binary)
            proc.stdin.write(approval)
            proc.stdin.close()
            until=time.monotonic()+90
            while time.monotonic()<until:
                assert proc.poll() is None,(label,'child exited before the requested boundary',proc.returncode)
                if after_effect:
                    if issued.exists() and not receipt.exists() and digest(nft())!=initial_sha:
                        break
                elif authorized.exists() and authorized.stat().st_nlink == 1 and not issued.exists():
                    break
                time.sleep(.002)
            else:
                raise TimeoutError(label)
            signal.pidfd_send_signal(fd,signal.SIGSTOP)
            _,status=os.waitpid(proc.pid,os.WUNTRACED)
            assert os.WIFSTOPPED(status) and os.WSTOPSIG(status)==signal.SIGSTOP
            image=nft()
            observed={'pid':proc.pid,'boot':boot,'approval':authorized.exists(),'issued':issued.exists(),
                      'receipt':receipt.exists(),'nftSha256':digest(image)}
            log(label+'-stopped',observed)
            assert observed['approval'] and not observed['receipt'] and observed['issued']==after_effect
            if after_effect: check_after(image)
            else: assert digest(image)==initial_sha
            signal.pidfd_send_signal(fd,signal.SIGKILL)
            assert proc.wait(10)==-signal.SIGKILL
        finally:
            if proc.poll() is None:
                # Resume this test child on an observation error. Inspect its outcome;
                # an inconclusive boundary must never be counted as a kill or replay.
                signal.pidfd_send_signal(fd,signal.SIGCONT)
                proc.wait(120)
            os.close(fd)
interrupt(False)
assert not issued.exists() and not receipt.exists()
first=call('retired-inverse-original')
assert first==prepared and digest(nft())==initial_sha
log('before-issue-original',first)
interrupt(True)
second=call('retired-inverse-original')
assert second['state']=='OUTCOME_UNKNOWN' and second['operationId']==operation and second['reviewSha256']==sha
assert issued.is_file() and not receipt.exists()
issued_identity=identity(issued)
before_resume=nft()
assert check_after(before_resume)==[120,45]
assert [identity(p) for p in protected]==anchors
log('after-kernel-original',{'original':second,'issuedIdentity':issued_identity,'kernel':digest(before_resume)})
reply=call('retired-inverse-apply',sha)
assert reply['state']=='RETIRED_INVERSE_APPLIED' and reply['readback']['generation']==review['expectedGeneration']+1
assert reply['readback']['restoredOriginalRules']==120 and reply['readback']['retainedRules']==45
assert issued_identity==identity(issued) and reply==json.loads(receipt.read_bytes())
assert reply==call('retired-inverse-original')==call('retired-inverse-apply',sha)
assert digest(nft())==digest(before_resume) and [identity(p) for p in protected]==anchors
log('reconciled',{'receipt':reply,'issuedIdentity':issued_identity,'kernel':digest(before_resume),
                  'restored':120,'unchanged':45,'protectedOriginals':len(anchors),'terminatedChildren':2})

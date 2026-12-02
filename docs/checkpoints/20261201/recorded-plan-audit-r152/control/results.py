from pathlib import Path
import collections
import hashlib
import io
import re
import shutil
import subprocess
import sys
import tarfile
import zipfile

root = Path(__file__).resolve().parent.parent
ev = root / "evidence"
def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()
def lines(file,pattern):
    return re.findall(pattern, file.read_text(), re.M)
old=lines(ev/'observe-old.log',r'^plan (\S+) session events=(\d+)$')
assert old==[('committed','2'),('rejected','0'),('duplicate','0'),('partial','1')]*2,old
print('OLD',old[:4])
run=ev/'release-runtime.log'
events=lines(run,r'^plan ([\w-]+) session events=(\d+) id=(op-[\w-]+)$')
expected=[('committed','1'),('same-value-commit','1'),('empty','0'),('rejected','0'),('duplicate','0'),('partial','0')]
assert [(n,c) for n,c,_ in events]==expected*2
audit=lines(run,r'^AUDIT (INFO|WARN) \{session.id=([^}]+)\} ConfigurationService - (Success|Failure) - Apply configuration plan (op-[\w-]+)$')
assert len(audit)==len(events)==12
for i,((name,count,op),(level,session,outcome,event_id)) in enumerate(zip(events,audit)):
    assert op==event_id and outcome==('Success' if count=='1' else 'Failure') and level==('INFO' if count=='1' else 'WARN')
    if i%6: assert session==audit[i-1][1]
    print('PLAN',i//6+1,name,op,outcome,level,count)
assert audit[0][1]!=audit[-1][1]
for i,raw in enumerate(lines(run,r'^partial CM instance exists; receipt UNKNOWN; snapshot path (.*)/snapshots$'),1):
    path=Path(raw)/'configuration-dispatch-journal-v1'
    original=ev/f'release-original-journal-{i}'
    if not original.exists(): shutil.copytree(path,original)
    commits=[]
    for member in sorted(path.rglob('*')):
        if member.is_file():
            copy=original/member.relative_to(path)
            assert sha(copy)==sha(member)
            commits.append((str(member.relative_to(path)),sha(member)))
    print('ARCHIVED',i,len(commits),'files from original journal')
committed = (root/'release/kura/kura/org.eclipse.kura.core.configuration/target/org.eclipse.kura.core.configuration-3.0.0-SNAPSHOT.jar')
api = root/'release/kura/kura/org.eclipse.kura.api/target/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar'
it = root/'release/kura/kura-osgi-tests/target'
assert sha(committed)==sha(it/'config-it-bundles/org.eclipse.kura.core.configuration.jar')
assert sha(api)==sha(it/'it-bundles/org.eclipse.kura.api.jar')
ui=root/'release/kura-management-ui/bundles/org.eclipse.kura.web2/target/org.eclipse.kura.web2-3.0.0-SNAPSHOT.jar'
proj={'org.eclipse.kura.api':api,'org.eclipse.kura.core.configuration':committed,'org.eclipse.kura.web2':ui}
found=collections.Counter()
checks=[]
for deb in sorted((root/'artifacts').glob('*.deb')):
    print('DEB',deb.name,sha(deb))
    with subprocess.Popen(['ar','-p',deb,'data.tar.gz'],stdout=subprocess.PIPE) as proc:
        with tarfile.open(fileobj=proc.stdout,mode='r|gz') as tar:
            for member in tar:
                p=Path(member.name)
                if not member.isfile() or p.suffix!='.jar':continue
                name=next((k for k in proj if p.name.startswith((k+'-',k+'_'))),None)
                if not name:continue
                data=tar.extractfile(member).read()
                actual=hashlib.sha256(data).hexdigest()
                assert actual==sha(proj[name]),p
                checks.append(f'{actual}  /{p}')
                found[name]+=1
                print('MEMBER',p,actual)
        proc.stdout.read()
        assert proc.wait()==0
assert set(found)==set(proj)
(ev/'installed-expected.sha256').write_text('\n'.join(checks)+'\n')

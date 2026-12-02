from pathlib import Path
import subprocess as sp,hashlib
from email.parser import Parser
import sys
base=Path(sys.argv[1]); image="sha256:3e3a89410d6117da4131929d92e4d91e56bb0c13f151ae1dcb120b505c142643"
def out(*args,**kwargs):return sp.check_output(args,**kwargs)
def git(repo,*args):return out('git','-C',repo,*args).decode().strip()
rows=[('kura-core.deb','kura','9f73769'),('kura-core-successor.deb','kura','ee09d81'),('kura-core-handback.deb','kura','5774072'),('kura-networking.deb','kura-networking','017fe03'),('agent.deb','kura-management-agent','b58b456'),('observer.deb','kura-management-agent','b58b456')]
versions=[];meta=[]
for name,repo,rev in rows:
    path=base/name
    member,=[x for x in out('ar','-t',path).decode().splitlines() if x.startswith('control.tar.')]
    ctrl=Parser().parsestr(out('tar','-xf','-','-O','./control',input=out('ar','-p',path,member)).decode())
    commit=git(repo,'rev-parse',rev+'^{commit}')
    git(repo,'merge-base','--is-ancestor',commit,'heyoulin-kura')
    assert rev in ctrl['Version']
    with path.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    print(name,commit,ctrl['Package'],ctrl['Version'],ctrl['Architecture'],sha,sep='\t',flush=True)
    meta.append(ctrl)
    if ctrl['Package']=='kura-core':
        versions.append(ctrl['Version'])
        assert 'kura-core-osgi-api2' in ctrl['Provides'].split(', ')
        assert ctrl['Architecture']=='arm64'
for idx in (0,1):
    git('kura','merge-base','--is-ancestor',rows[idx][2],rows[idx+1][2])
required=[dep for dep in meta[3]['Depends'].split(', ') if dep.startswith('kura-core-')]
assert required and all(set(required)<=set(c['Provides'].split(', ')) for c in meta[:3])
assert meta[5]['Depends'].split(', ')[0]==f"kura-management-agent (= {meta[4]['Version']})"
assert meta[4]['Architecture']=='arm64' and meta[3]['Architecture']==meta[5]['Architecture']=='all'
git('kura-management-agent','merge-base','--is-ancestor','69765de',rows[4][2])
sub=out('docker','--context','orbstack','run','--rm','--read-only','--cap-drop=ALL','--network','none','--memory','64m','--entrypoint','/bin/sh',image,'-ec','test "$(dpkg --print-architecture)" = arm64 && dpkg --compare-versions "$1" lt "$2" && dpkg --compare-versions "$2" lt "$3" && dpkg --compare-versions "$1" ge 6.0.0~ && dpkg --compare-versions "$3" lt 7.0.0~','check',*versions)
print('Debian arm64 version order, Networking Provides, observer exact dependency and Git ancestry OK')

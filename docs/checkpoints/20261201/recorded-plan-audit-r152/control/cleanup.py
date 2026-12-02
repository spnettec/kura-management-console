from pathlib import Path
import subprocess
import shutil
import json
import hashlib
root=Path(__file__).resolve().parent.parent
assert root.name=='recorded-plan-audit-r152'
ev=root/'evidence'
for stage in ('release-deb','release-runtime','release-ui','completed-upgrade','park'):
    assert (ev/(stage+'.exit')).read_text().strip()=='0'
for p in (root/'artifacts').glob('*.deb'):
    assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest() in (ev/'results.log').read_text()
core=root/'release/kura/kura/distrib'
ui=root/'release/kura-management-ui/bundles/org.eclipse.kura.web2/target'
paths=[root/'cache',core/'target',core/'kura-core/target',ui/'gwt-unitCache',ui/'gwt-webapp']
def run(*args):return subprocess.check_output(args,text=True)
ids=run('docker','--context','orbstack','ps','-aq').split()
mounts=[Path(m['Source']).resolve() for c in json.loads(run('docker','--context','orbstack','inspect',*ids)) for m in c['Mounts'] if m.get('Source')]
opened=[Path(l[1:]) for l in run('lsof','-nP','-Fn').splitlines() if l.startswith('n/')]
for p in paths:
    assert p.resolve()==p and p.is_dir(),p
    assert not any(p==x or p in x.parents for x in opened),p
    assert not any(p==x or p in x.parents or x in p.parents for x in mounts),p
def free():return int(run('df','-k',root).splitlines()[-1].split()[3])
before=free()
total=0
for p in paths:
    k=int(run('du','-sk',p).split()[0])
    shutil.rmtree(p)
    total+=k
    print(p.relative_to(root), k,sep='\t')
after=free()
print('directory_removed_KiB',total,'host_before_KiB',before,'host_after_KiB',after,'host_delta_KiB',after-before,sep='\t')

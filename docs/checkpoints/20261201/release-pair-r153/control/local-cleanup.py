from pathlib import Path
import hashlib, json, subprocess
root=Path(__file__).resolve().parent.parent
base=root.parent
assert root.name=='release-pair-r153' and (root/'evidence/park.exit').read_text().strip()=='0'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(*cmd):return subprocess.check_output(cmd,text=True)
sources=[next((base/folder).glob(pattern)) for folder,pattern in [
    ('recorded-plan-audit-r152/artifacts','*_arm64.deb'),
    ('nm-maintenance-first-lock-r143/agent-deb','*.deb'),
    ('nm-companion-removal-r144b/agent-deb','*.deb')]]
core,old,new=map(sha,sources)
assert (root/'evidence/predecessor.pair').read_text().split()==[core,old]
assert (root/'evidence/successor.pair').read_text().split()==[core,new]
files={root/'share/packages'/(h+'.deb'):h for h in [core,old,new]}
files[root/'lab/old-run/share/kura-core.deb']=core
files[root/'lab/old-run/share/kura-management-agent.deb']=old
used=[Path(x[1:]) for x in run('lsof','-nP','-Fn').splitlines() if x.startswith('n/')]
ids=run('docker','--context','orbstack','ps','-aq').split()
mounts=[Path(m['Source']).resolve() for c in json.loads(run('docker','--context','orbstack','inspect',*ids)) for m in c['Mounts'] if m.get('Source')]
for p,h in files.items():
    assert p.resolve()==p and sha(p)==h and p not in used
    assert not any(m==p or m in p.parents for m in mounts)
before=int((root/'evidence/cleanup-before').read_text())
total=0
for p in files:
    size=int(run('du','-k',p).split()[0])
    total+=size
    print(p.relative_to(root),size,sep='\t')
    p.unlink()
after=int(run('df','-k',root).splitlines()[-1].split()[3])
print('workspace_removed_KiB',total,'host_before_KiB',before,'host_after_KiB',after,'host_delta_KiB',after-before,sep='\t')

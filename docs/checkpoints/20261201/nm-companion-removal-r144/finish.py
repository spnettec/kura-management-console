import csv,hashlib,json,subprocess as sp
from pathlib import Path
base=Path.cwd()/'.management-restart-20261201'
a=base/'nm-companion-removal-r144'
b=base/'nm-companion-removal-r144b'
v=Path('kura-management-console/docs/checkpoints/20261201/nm-companion-removal-r144')
def cmd(*args):return sp.check_output(list(args),text=True).strip()
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
d=['docker','--context','orbstack']
ids=[(p.parent.parent.name,p.stem,p.read_text().strip()) for p in [a/'evidence/prior.id',a/'evidence/current.id',b/'evidence/current.id']]
info=json.loads(cmd(*d,'inspect',*[i for _,_,i in ids]))
with (v/'identities.tsv').open('w') as f:
    print('scene\tstage\tname\tcontainerId\tstate\texit\tbaseImage',file=f)
    for (scene,stage,i),c in zip(ids,info):
        assert c['Id']==i and c['State']['Status']=='exited' and c['State']['ExitCode']==0 and not c['State']['OOMKilled']
        assert not c['Mounts'] and c['HostConfig']['NetworkMode']=='none'
        print(scene,stage,c['Name'],i,'exited',0,c['Image'],sep='\t',file=f)
assert set(cmd(*d,'ps','--no-trunc','--format','{{.ID}} {{.Names}}').splitlines())==set((a/'evidence/docker-before').read_text().splitlines())
def inventory(data):return sorted((x['id'],x['name'],x['state']) for x in data)
old=json.loads((a/'private/orb-before.json').read_text())
new=json.loads(cmd('orbctl','list','-f','json'))
assert inventory(old)==inventory(new)
assert [x['name'] for x in new if x['state']=='running']==['yofc-publication-r21-20261201']
assert cmd('prlctl','list','-a')==(a/'private/parallels-before').read_text().strip()
assert all(int((b/f'evidence/{n}.exit').read_text())==0 for n in ['current-install','current-writer','current-runtime','fences-clean','stop-boundary','journal-pending','cold-read','regress','linux-packaging','agent-package','rust-build'])
assert (a/'evidence/prior-removal.exit').read_text().strip()=='1' and (a/'evidence/fences-clean.exit').read_text().strip()=='1'
with (v/'exit-codes.tsv').open('w') as f:
    print('scene\tstage\texit',file=f)
    for scene in (a,b):
        for p in sorted((scene/'evidence').glob('*.exit')):print(scene.name,p.stem,p.read_text().strip(),sep='\t',file=f)
for row in csv.DictReader((v/'artifacts.tsv').open(),delimiter='\t'):
    p=base/row['scene']/row['artifact']
    assert p.stat().st_size==int(row['bytes']) and sha(p)==row['sha256']
allids=cmd(*d,'ps','-aq').split()
mounts=[Path(m['Source']) for c in json.loads(cmd(*d,'inspect',*allids)) for m in c['Mounts'] if m['Type']=='bind']
def du(p):return int(cmd('du','-sk',str(p)).split()[0])
def df():return int(cmd('df','-k','.').splitlines()[-1].split()[3])
with (v/'disk.tsv').open('x') as f:
    print('scene\tdirectoryBeforeKiB\tdirectoryAfterKiB\thostFreeBeforeKiB\thostFreeAfterKiB\tretainedElfSha256',file=f)
    for scene in (a,b):
        p=scene/'agent-target/release/yofc-management-agent'
        if p!=p.resolve() or any(p==m or m in p.parents for m in mounts):raise ValueError('ELF is bound')
        assert sp.run(['lsof','-nP',str(p)],stdout=sp.DEVNULL).returncode==1
        retained=scene/'agent-deb/root/usr/bin/yofc-management-agent'
        h=sha(retained);assert sha(p)==h
        used,avail=du(p.parent),df()
        p.unlink()
        assert sha(retained)==h
        print(scene.name,used,du(p.parent),avail,df(),h,sep='\t',file=f)
print('3 isolated containers parked; original VM and running container inventories verified; package digests verified')

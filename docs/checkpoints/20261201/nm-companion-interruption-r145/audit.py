import csv,hashlib,json,subprocess as sp,tarfile
from pathlib import Path
base=Path('.management-restart-20261201')
scene=base/'nm-companion-interruption-r145'
pair=base/'nm-companion-removal-r144b'
e=scene/'evidence'
def out(*args):return sp.check_output(args,text=True).strip()
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def inventory(data):return sorted((x['id'],x['name'],x['state']) for x in data)
d=['docker','--context','orbstack']
assert inventory(json.loads(out('orbctl','list','-f','json')))==inventory(json.loads((scene/'private/orb-before.json').read_bytes()))
assert out('prlctl','list','-a')==(scene/'private/prl-before').read_text().strip()
assert set(out(*d,'ps','--no-trunc','--format','{{.ID}} {{.Names}}').splitlines())==set((e/'docker-before').read_text().splitlines())
assert sorted(out(*d,'volume','ls','-q').splitlines())==sorted((scene/'private/volumes-before').read_text().splitlines())
cid=(e/'current.id').read_text().strip()
c=json.loads(out(*d,'inspect',cid))[0]
assert c['Id']==cid and c['Name']=='/yofc-nm-removal-r145' and not c['Mounts'] and c['HostConfig']['NetworkMode']=='none'
assert c['State']['Status']=='exited' and c['State']['ExitCode']==0 and not c['State']['OOMKilled']
assert ' '.join([cid,c['Image'],c['GraphDriver']['Data']['UpperDir']])==(scene/'private/original-overlay').read_text().strip()
(e/'container.json').write_text(json.dumps(dict(name=c['Name'],id=cid,baseImage=c['Image'],upperDirSha256=hashlib.sha256(c['GraphDriver']['Data']['UpperDir'].encode()).hexdigest(),network='none',mounts=[],state='exited',exitCode=0,oomKilled=False),indent=2)+'\n')
assets=[('agent-deb','/usr/bin/yofc-management-agent',None),('observer-deb','/usr/lib/kura-management-nm-observer/maintenance.py',None),('observer-deb','/var/lib/dpkg/info/kura-management-nm-observer.prerm','DEBIAN/prerm')]
with (e/'installed-payload.tsv').open('w') as report:
    print('installedPath\tsha256\tpairedPackage',file=report)
    for kind,path,control in assets:
        with sp.Popen([*d,'cp',cid+':'+path,'-'],stdout=sp.PIPE) as proc:
            with tarfile.open(fileobj=proc.stdout,mode='r|*') as archive:
                member=archive.next()
                assert member.isfile()
                expected=sha(pair/kind/'root'/(control or path.lstrip('/')))
                assert hashlib.file_digest(archive.extractfile(member),'sha256').hexdigest()==expected
                assert archive.next() is None
            proc.stdout.read()
            assert proc.wait()==0
        print(path,expected,next((pair/kind).glob('*.deb')).name,sep='\t',file=report)
names=('before','stopped-before-disable','after-abort','cold','busy-continuation','removed','reinstalled','cold-reinstalled')
history={name:json.loads((e/(name+'.json')).read_bytes()) for name in names}
before=history['before']
for x in history.values():
    assert (x['files'],x['agentPkg'],x['rootInode'])==(before['files'],before['agentPkg'],before['rootInode'])
for n in ('kura-management-agent-v2.service','NetworkManager.service'):
    prev=[history[k]['services'][n]['InvocationID'] for k in names]
    assert len(set(prev[:3]))==1 and len(set(prev[3:7]))==1 and len({prev[0],prev[3],prev[7]})==3
with (e/'phase-table.tsv').open('w') as f:
    print('phase\tdpkg\tobserver\twriter\tfirewallBoot\trootDevice:inode',file=f)
    for n,x in history.items():
        def state(unit):
            u=x['services'][unit]
            return u['ActiveState']+'/'+(u.get('UnitFileState') or u['LoadState'])
        print(n,x['pkg'],state('kura-management-nm-observer.socket'),state('kura-management-nm-writer.socket'),state('kura-management-nm-firewall-boot.service'),f"{x['rootDevice']}:{x['rootInode']}",sep='\t',file=f)
print('8 snapshots, 5 original files, same container writable layer, 3 installed payloads and host resource inventories verified')

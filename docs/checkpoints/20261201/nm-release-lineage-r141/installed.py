"""Read allowlisted R140 installed payload from the stopped original container."""
import argparse
from collections import defaultdict
import hashlib
from pathlib import Path, PurePosixPath
import subprocess
import tarfile
from verify_cohorts import inspect

docker = ['docker', '--context','orbstack']
identity = '5f69a2703e34127c7a6751e0ad1e8f8ae7f3f7eed690198d71dc28f76e064eb9'
def stopped():
    result=subprocess.check_output([*docker,'inspect','--format','{{.Id}} {{.Name}} {{.State.Status}} {{.State.ExitCode}} {{json .Mounts}}',identity],text=True).strip()
    if result != f'{identity} /yofc-nm-publish-r140-20261203 exited 0 []':
        raise RuntimeError(f'original R140 identity or state changed: {result}')
    return result

def collect(package):
    expected={}
    inspect(package, expected)
    # postinst removes the unit staging directory after installing its files.
    mapped={}
    for path, entry in expected.items():
        if path.parts[:2] == ('opt','eclipse') and path.parts[3] == 'install':
            path=PurePosixPath('usr/lib/systemd/system')/path.name
        if path in mapped and mapped[path][0]!=entry[0]:
            raise ValueError(f'conflicting archive sources for {path}')
        mapped[path]=entry
    expected=mapped
    groups=defaultdict(set)
    for path in expected:
        parts=path.parts
        if parts[:2]==('opt','eclipse'):
            group=PurePosixPath(*parts[:4])
        elif parts[:2]==('usr','libexec'):
            group=PurePosixPath(*parts[:3])
        elif parts[:4]==('usr','lib','systemd','system'):
            group=PurePosixPath(*parts[:4])
        else:
            raise ValueError(f'unrecognized package path {path}')
        groups[group].add(path)
    rows={}
    for base, files in sorted(groups.items()):
        with subprocess.Popen([*docker,'cp',f'{identity}:/{base}','-'], stdout=subprocess.PIPE) as proc:
            with tarfile.open(fileobj=proc.stdout,mode='r|') as tar:
                for member in tar:
                    path=base.parent/PurePosixPath(member.name)
                    if path not in files:
                        continue
                    if path in rows or not member.isfile():
                        raise ValueError(f'unexpected entry at {path}')
                    sha=hashlib.file_digest(tar.extractfile(member),'sha256').hexdigest()
                    rows[path]=(sha,member.uid,member.gid,member.mode)
            proc.stdout.read()
            if proc.wait():
                raise RuntimeError(f'cannot read {base}')
    failed=False
    for path in sorted(expected):
        if path not in rows or rows[path][0]!=expected[path][0] or (path.parts[:2]==('usr','libexec') and rows[path]!=expected[path]):
            failed=True
            print('DIFFERENT',path,'expected',expected[path],'observed',rows.get(path),flush=True)
    if failed:
        raise ValueError('installed file set or contents/metadata differ')
    for path,(sha,uid,gid,mode) in sorted(rows.items()):
        print(sha,uid,gid,oct(mode),path,sep='\t')
    print(f'VERIFIED {len(rows)} files, including {sum(p.suffix==".jar" for p in rows)} JARs')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package',type=Path)
    package=parser.parse_args().package
    print(stopped(),flush=True)
    collect(package)
    print(stopped())

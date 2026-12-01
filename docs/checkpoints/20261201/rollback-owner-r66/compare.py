import hashlib
import subprocess
import sys
import tarfile
from pathlib import Path

def entries(path):
    records = {}
    with subprocess.Popen(['ar','-p',path,'data.tar.gz'],stdout=subprocess.PIPE) as ar:
        with tarfile.open(fileobj=ar.stdout,mode='r|gz') as archive:
            for item in archive:
                digest = hashlib.file_digest(archive.extractfile(item), 'sha256').hexdigest() if item.isfile() else ''
                records[item.name] = (item.type,item.mode,item.uid,item.gid,item.linkname,digest)
        ar.stdout.read()
        assert ar.wait() == 0
    return records

old,new=map(entries,sys.argv[1:])
assert old.keys()==new.keys()
for path in sorted(new):
    assert old[path][:-1]==new[path][:-1], path
    if old[path]!=new[path]:
        print(path, old[path][-1], new[path][-1], sep='\t')
print('compared',len(new),sep='\t')

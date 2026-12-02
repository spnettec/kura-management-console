from pathlib import Path
import hashlib, subprocess, sys, tarfile
deb, dest = map(Path,sys.argv[1:])
with subprocess.Popen(['ar','-p',deb,'data.tar.gz'],stdout=subprocess.PIPE) as proc:
    with tarfile.open(fileobj=proc.stdout,mode='r|gz') as archive:
        for member in archive:
            path=Path(member.name)
            if not member.isfile() or 'plugins' not in path.parts or path.suffix!='.jar': continue
            data=archive.extractfile(member).read()
            output=dest/path.name
            if output.exists():
                assert output.read_bytes()==data, path
            else:
                output.write_bytes(data)
            print(path,hashlib.sha256(data).hexdigest(),sep='\t')
    proc.stdout.read()
    assert proc.wait()==0

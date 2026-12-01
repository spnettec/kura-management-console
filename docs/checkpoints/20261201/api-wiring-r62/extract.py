from pathlib import Path
from hashlib import sha256
import subprocess, tarfile, sys
root=Path(sys.argv[1])
for deb in map(Path,sys.argv[2:]):
    print('DEB',deb.name,sha256(deb.read_bytes()).hexdigest(),sep='\t')
    with subprocess.Popen(['ar','-p',deb,'data.tar.gz'], stdout=subprocess.PIPE) as proc:
        with tarfile.open(fileobj=proc.stdout, mode='r|gz') as tar:
            for item in tar:
                if not item.isfile() or not item.name.endswith('.jar') or not any(key in item.name for key in ['/plugins/','/siblings/']): continue
                blob=tar.extractfile(item).read()
                path=root/Path(item.name).name
                if path.exists() and path.read_bytes()!=blob: raise ValueError(path)
                path.write_bytes(blob)
                print('JAR',deb.name,item.name,sha256(blob).hexdigest(),sep='\t')
        proc.stdout.read()
        assert proc.wait()==0

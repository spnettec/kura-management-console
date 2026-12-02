import hashlib
import os
from pathlib import Path
import subprocess
root=Path('/srv/yofc-r153')
assert os.uname().nodename=='yofc-release-pair-r153-20261203'
assert (root/'original.root').read_text().strip()==subprocess.check_output(['stat','-c','%d:%i','/'],text=True).strip()
core,old=(root/'predecessor.pair').read_text().split()
same,new=(root/'successor.pair').read_text().split()
assert core==same and old!=new
paths={root/'packages'/(h+'.deb'):h for h in (core,old,new)}
paths.update({Path('/tmp/e2e/debs/kura-core.deb'):core,Path('/tmp/e2e/debs/kura-management-agent.deb'):old})
for path,h in paths.items():
    assert path.resolve()==path and path.is_file()
    with path.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==h
for p in Path('/proc').glob('[0-9]*/fd/*'):
    try: target=os.readlink(p)
    except FileNotFoundError: continue
    except PermissionError: continue
    assert Path(target) not in paths
before=sum(p.stat().st_blocks*512 for p in paths)
for p in paths:p.unlink()
print('guest_download_removed_bytes',before,sep='\t')

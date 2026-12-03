#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
id=$(cat "$r/evidence/id")
phase=$1
case "$phase" in baseline|fixed|cold|disabled|absent|reenabled|park) ;; *) exit 2;; esac
docker --context orbstack exec -i "$id" python3 - "$phase" > "$r/evidence/data-$phase.json" <<'GUEST'
from pathlib import Path
import hashlib,json,subprocess,sys
assert subprocess.check_output(['stat','-c','%d:%i','/'],text=True).strip()=='1048696:12970533'
volume=json.loads(subprocess.check_output(['docker','volume','inspect','r207-business']))[0]
assert volume['Labels']=={'org.yofc.kura.fixture':'r207-business'}
directory=Path(volume['Mountpoint'])
assert str(directory)=='/var/lib/yofc-r207-docker/volumes/r207-business/_data'
rows=[]
for name in ('original','index.html','start-history'):
    path=directory/name
    if sys.argv[1] == 'baseline' and not path.exists():
        rows.append(dict(name=name,absent=True)); continue
    assert path.is_file() and not path.is_symlink()
    value=path.read_bytes()
    stat=path.stat()
    rows.append(dict(name=name,sha256=hashlib.sha256(value).hexdigest(),inode=stat.st_ino,
                     device=stat.st_dev,mode=oct(stat.st_mode&0o777),uid=stat.st_uid,gid=stat.st_gid,
                     value=value.decode()))
containers=subprocess.check_output(['docker','ps','-a','--no-trunc','--format','{{.ID}} {{.Names}} {{.Status}}'],text=True)
print(json.dumps(dict(phase=sys.argv[1],volume=volume,files=rows,containers=containers),indent=2))
GUEST

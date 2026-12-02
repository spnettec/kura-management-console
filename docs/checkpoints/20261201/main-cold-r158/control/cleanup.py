import os
from pathlib import Path
import shutil
import subprocess

root=Path('/srv/yofc-r158')
cache=root/'framework-successor'
assert Path('/etc/hostname').read_text().strip()=='yofc-main-cold-r158-20261203'
assert subprocess.check_output(['stat','-c','%d:%i','/'],text=True).strip()==(root/'root').read_text().strip()
assert cache.is_dir() and not cache.is_symlink() and cache.resolve()==cache
assert (cache/'org.eclipse.osgi').is_dir()
seen,unknown=set(),set()
for proc in Path('/proc').glob('[0-9]*'):
    try:
        for f in (proc/'fd').iterdir():
            try:
                dest=os.readlink(f)
                if dest==str(cache) or dest.startswith(str(cache)+'/'): seen.add(proc.name)
            except FileNotFoundError: pass
            except PermissionError: unknown.add(proc.name)
        for line in (proc/'maps').read_text().splitlines():
            if str(cache)+'/' in line: seen.add(proc.name)
    except (FileNotFoundError,ProcessLookupError): pass
    except PermissionError: unknown.add(proc.name)
print('open_cache_consumers',len(seen),'unreadable_processes',len(unknown))
before=int(subprocess.check_output(['du','-sk',cache],text=True).split()[0])
if not seen and not unknown:
    shutil.rmtree(cache)
    print('cache_removed_kib',before)
else:
    print('cache_retained_kib',before,'cache_removed_kib',0)

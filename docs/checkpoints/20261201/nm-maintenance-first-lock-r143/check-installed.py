"""Read the packaged inspector while another process holds the original first-write lock."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
root=Path('/var/lib/kura-management-nm-writer')
assert not root.exists() and os.geteuid()==0
root.mkdir(mode=0o700)
lock=root/'system-change.lock'
def inspect():
    result=subprocess.run(['/usr/bin/yofc-management-agent','inspect-native-nm-writer-maintenance'],capture_output=True,text=True,timeout=5,check=True)
    return json.loads(result.stdout)
def same(category):
    return {'nmOwnership':category,'networkManager':category}
assert inspect()==same('ABSENT') and list(root.iterdir())==[]
with lock.open('xb') as writer:
    os.fchmod(writer.fileno(),0o600)
    fcntl.flock(writer,fcntl.LOCK_EX)
    before=lock.stat()
    held=inspect()
    print('exclusive held, no journal',json.dumps(held,sort_keys=True),flush=True)
    assert list(root.iterdir())==[lock]
    after=lock.stat()
    assert (before.st_dev,before.st_ino,before.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_ctime_ns)
    with lock.open('rb') as reader:
        try:fcntl.flock(reader,fcntl.LOCK_SH|fcntl.LOCK_NB)
        except BlockingIOError:pass
        else:raise AssertionError('original writer no longer holds the lock')
unlocked=inspect()
print('writer released',json.dumps(unlocked,sort_keys=True),flush=True)
assert unlocked==same('ABSENT') and list(root.iterdir())==[lock]
print('root',root.stat().st_dev,root.stat().st_ino,'lock',before.st_ino,flush=True)
assert held==same('UNVERIFIED'), 'maintenance inspection reported an empty state while the first writer held its lock'

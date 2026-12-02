"""One-shot observation from PID 1 during the real socket shutdown on the R144b fixture."""
import fcntl, os, socket
from pathlib import Path
assert socket.gethostname()=='yofc-nm-remove-r144b-current'
with Path('/srv/r144-stop-locks.tsv').open('x') as output:
    for path in ('/run/lock/kura-management-agent-setup.lock',
                 '/var/lib/kura-management-nm-writer/system-change.lock',
                 '/var/lib/kura-management-agent-runtime/system-change.lock'):
        with open(path,'rb') as stream:
            fd=stream.fileno()
            try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:print(path,os.fstat(fd).st_dev,os.fstat(fd).st_ino,'busy',sep='\t',file=output)
            else:raise AssertionError(path+' unlocked while systemd stops the original socket')

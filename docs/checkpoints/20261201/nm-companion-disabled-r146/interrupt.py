from observe import *
import fcntl,signal,time

def wait(label,fn,seconds=20):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        value=fn()
        if value:return value
        time.sleep(.025)
    raise RuntimeError('Timed out: '+label)
def args(pid):return Path(f'/proc/{pid}/cmdline').read_bytes().rstrip(b'\0').decode().split('\0')
def child(pid):
    cs=Path(f'/proc/{pid}/task/{pid}/children').read_text().split()
    assert len(cs)==1,(pid,cs)
    return int(cs[0])
def state(pid):return next(l.split()[1] for l in Path(f'/proc/{pid}/status').read_text().splitlines() if l.startswith('State:'))

assert socket.gethostname()==NAME
BASE.mkdir(mode=0o700)
before=snapshot();save('before',before);check_units(before,'active','enabled')
assert before['pkg']=='install ok installed '+VERSION
assert json.loads(run('/usr/sbin/kura-agent-setup','inspect'))['readiness']=='READY'
hook=Path('/run/systemd/system/kura-management-nm-observer.socket.d');hook.mkdir()
(hook/'r146.conf').write_text('[Socket]\nExecStopPost=/usr/bin/python3 -I -B /srv/barrier.py\n')
barrier=Path('/run/r146');barrier.mkdir(mode=0o700)
sp.run(['systemctl','daemon-reload'],check=True)
with (BASE/'dpkg-interrupted.log').open('x') as log:
    dpkg=sp.Popen(['/usr/bin/dpkg','--remove',PKG],stdout=log,stderr=sp.STDOUT)
    fd=os.pidfd_open(dpkg.pid);stopped=False
    try:
        wait('callback while dpkg waits on its maintainer',lambda:(barrier/'at-stop').exists() and dpkg.poll() is None)
        assert args(dpkg.pid)==['/usr/bin/dpkg','--remove',PKG]
        helper=child(dpkg.pid)
        assert args(helper)==['/usr/bin/python3','-I','-B','/usr/lib/kura-management-nm-observer/maintenance.py']
        assert args(child(helper))==['/usr/bin/systemctl','stop',*SOCKETS,BOOT]
        signal.pidfd_send_signal(fd,signal.SIGSTOP);stopped=True
        wait('original dpkg suspended',lambda:state(dpkg.pid)=='T')
        (barrier/'release').touch(exist_ok=False)
        wait('installed helper concluded stop and disable',lambda:state(helper)=='Z')
        assert int(Path(f'/proc/{helper}/stat').read_text().rsplit(')',1)[1].split()[49])==0
        mid=snapshot();save('disabled-before-unlink',mid)
        check_units(mid,'inactive','disabled');check_files(mid,before);assert_services(mid,before)
        assert mid['services'][BOOT]['UnitFileState']=='disabled'
        assert mid['pkg']=='deinstall ok half-configured '+VERSION
        assert Path('/usr/lib/kura-management-nm-observer/maintenance.py').is_file()
        assert Path('/usr/lib/systemd/system/kura-management-nm-writer.socket').is_file()
        print('original dpkg',dpkg.pid,'prerm',helper,'exit=0; disable complete; package files present',flush=True)
        signal.pidfd_send_signal(fd,signal.SIGKILL);stopped=False
    finally:
        (barrier/'release').touch(exist_ok=True)
        if stopped:signal.pidfd_send_signal(fd,signal.SIGCONT)
        os.close(fd)
    assert dpkg.wait(timeout=20)==-signal.SIGKILL
print((BASE/'dpkg-interrupted.log').read_text(),flush=True)
after=snapshot();save('after-interrupt',after)
assert after==mid,(after,mid)
audit=run('dpkg','--audit')
print('original dpkg wait status -9; dpkg audit:\n'+audit,flush=True)
assert PKG in audit
for name in ('/run/lock/kura-management-agent-setup.lock','/var/lib/kura-management-nm-writer/system-change.lock','/var/lib/kura-management-agent-runtime/system-change.lock'):
    with open(name,'rb') as lock:fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)

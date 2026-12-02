from observe import *
import fcntl,signal,time

def wait(label,fn,seconds=12):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        value=fn()
        if value:return value
        time.sleep(.02)
    raise RuntimeError('Timed out: '+label)
def cmdline(pid):
    return Path(f'/proc/{pid}/cmdline').read_bytes().rstrip(b'\0').decode().split('\0')
def only_child(pid):
    children=Path(f'/proc/{pid}/task/{pid}/children').read_text().split()
    assert len(children)==1,(pid,children)
    return int(children[0])
def status(pid):
    return next(line.split()[1] for line in Path(f'/proc/{pid}/status').read_text().splitlines() if line.startswith('State:'))

assert socket.gethostname()==NAME
BASE.mkdir(mode=0o700)
before=snapshot()
check_units(before,'active','enabled')
assert before['pkg']=='install ok installed '+VERSION and before['services'][BOOT]['UnitFileState']=='enabled'
assert json.loads(run('/usr/sbin/kura-agent-setup','inspect'))['readiness']=='READY'
save('before',before)
barrier=Path('/run/r145')
barrier.mkdir(mode=0o700)
hook=Path('/run/systemd/system/kura-management-nm-observer.socket.d')
hook.mkdir()
(hook/'r145.conf').write_text('[Socket]\nExecStopPost=/usr/bin/python3 -I -B /srv/barrier.py\n')
sp.run(['systemctl','daemon-reload'],check=True)
with (BASE/'dpkg-interrupted.log').open('x') as log:
    dpkg=sp.Popen(['/usr/bin/dpkg','--remove',PKG],stdout=log,stderr=sp.STDOUT)
    wait('PID 1 stop callback',lambda:(barrier/'at-stop').exists() and dpkg.poll() is None)
    helper=only_child(dpkg.pid)
    assert cmdline(helper)==['/usr/bin/python3','-I','-B','/usr/lib/kura-management-nm-observer/maintenance.py'],cmdline(helper)
    handle=os.pidfd_open(helper)
    stopped=False
    try:
        assert helper==only_child(dpkg.pid)
        child=only_child(helper)
        assert cmdline(child)==['/usr/bin/systemctl','stop',*SOCKETS,BOOT]
        signal.pidfd_send_signal(handle,signal.SIGSTOP);stopped=True
        wait('helper stopped',lambda:status(helper)=='T')
        (barrier/'release').touch(exist_ok=False)
        wait('actual systemctl stop completed',lambda:status(child)=='Z')
        # For /proc/PID/stat field 52 is the wait status of the finished child.
        assert int(Path(f'/proc/{child}/stat').read_text().rsplit(')',1)[1].split()[49])==0
        mid=snapshot()
        check_units(mid,'inactive','enabled')
        assert mid['services'][BOOT]['UnitFileState']=='enabled'
        check_files(mid,before);assert_services(mid,before)
        save('stopped-before-disable',mid)
        print('dpkg',dpkg.pid,'maintainer',helper,'systemctl',child,'child exit=0; original helper held before disable',flush=True)
        signal.pidfd_send_signal(handle,signal.SIGKILL);stopped=False
    finally:
        (barrier/'release').touch(exist_ok=True)
        if stopped:signal.pidfd_send_signal(handle,signal.SIGCONT)
        os.close(handle)
    code=dpkg.wait(timeout=30)
    assert code==1,code
print((BASE/'dpkg-interrupted.log').read_text())
after=snapshot()
check_units(after,'inactive','enabled')
assert after['pkg']=='deinstall ok installed '+VERSION and after['services'][BOOT]['UnitFileState']=='enabled'
check_files(after,before);assert_services(after,before)
save('after-abort',after)
assert run('dpkg','--audit')==''
for name in ('/run/lock/kura-management-agent-setup.lock','/var/lib/kura-management-nm-writer/system-change.lock','/var/lib/kura-management-agent-runtime/system-change.lock'):
    with open(name,'rb') as lock:fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
print('dpkg exit=1, installed package, locks released, both sockets inactive and enabled, business services continuous')

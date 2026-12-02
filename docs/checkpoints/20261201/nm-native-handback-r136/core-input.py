"""Submit R135's source-checked candidate to installed Core, preserving the original operation."""
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys

HOME = Path('/opt/eclipse/kura')
BASE = Path('/srv/yofc-r133')
CANDIDATE = '4691a874358a9c8752c7993352166a1dd7ea1b802fb40e30c6ef181df619d1d6'
SOURCE = '1c1272ca5a5e6c19fcd37cd917092bf3e077ca8e421b1dc63901540b054295c6'


def call(*args):
    result = subprocess.run(['/usr/bin/python3', '-I', '-B', str(HOME / 'bin/kura_key_service.py'),
                             '--recovery-input', *args], capture_output=True, timeout=120)
    if result.returncode:
        print('Core CLI', args[0], 'exit', result.returncode, result.stderr.decode().strip()[-320:], flush=True)
        raise SystemExit(result.returncode)
    return json.loads(result.stdout)


def main(boot, identity, mode):
    assert not sys.flags.optimize and Path('/proc/sys/kernel/random/boot_id').read_text().strip() == boot
    assert os.uname().nodename == 'yofc-nm-native-interruption-r133-20261202'
    assert (BASE / 'operation.id').read_text().strip() == 'bb32c2de-d4fb-4cf6-8bc0-1d5b34fce233'
    assert (BASE / 'matrix-operation.id').read_text().strip() == 'cd2c5ad6-1295-48c8-81b6-9e6d982e567c'
    assert subprocess.check_output(['systemctl','show','-P','MainPID','kura.service'],text=True).strip() == '0'
    writer = Path('/var/lib/kura-management-nm-writer')
    assert (writer.stat().st_dev, writer.stat().st_ino) == (2050, 2883592)
    assert json.loads((writer/'firewall'/f'retired-inverse-{boot}-receipt.json').read_bytes())['state'] == 'RETIRED_INVERSE_APPLIED'
    snapshots = HOME/'user/snapshots'
    highest = max(snapshots.glob('snapshot_*.xml'),key=lambda p:int(p.stem.split('_')[1]))
    assert hashlib.sha256(highest.read_bytes()).hexdigest() == SOURCE
    candidate = BASE/'r135-candidate'/(CANDIDATE+'.xml')
    assert hashlib.sha256(candidate.read_bytes()).hexdigest() == CANDIDATE
    sys.path.insert(0, str((HOME/'bin').resolve(strict=True)))
    import kura_key_service as protocol
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(25)
        client.connect(protocol.SOCKET)
        assert protocol.peer(client)[1] == 0
        protocol.send_frame(client, {'schema':1, 'action':'core-validation-info'})
        client.shutdown(socket.SHUT_WR)
        info = protocol.decode(protocol.read_frame(client))
        assert client.recv(1)==b'' and info.get('state')=='CORE_CREDENTIALS_READY', info.get('error')
    before = call('original', identity)
    if mode == 'stage':
        assert before['state'] == 'RECOVERY_INPUT_ABSENT'
        staged = call('stage', identity, str(candidate), CANDIDATE, 'plain', 'logical-v1', info['bindingSha256'])
    else:
        staged = before
    assert staged == call('original', identity) and staged['state'] == 'RECOVERY_INPUT_STAGED'
    assert staged['snapshotSha256'] == CANDIDATE and staged['bindingSha256'] == info['bindingSha256']
    assert staged['restoreId'] == identity and staged['root'] == {'device':'2050','inode':'2'}
    print('Core staged', json.dumps(staged, sort_keys=True), flush=True)
    if mode in ('stage','prepare'):
        prepared = call('prepare-main', identity)
        print('Core prepared',json.dumps(prepared,sort_keys=True),flush=True)
    observed = call('inspect-main', identity)
    print('Core inspected', json.dumps({k:observed.get(k) for k in ('restoreId','state','planSha256','root')},sort_keys=True))
    assert observed['state']=='MAIN_LAUNCH_PREPARED'
    assert hashlib.sha256(highest.read_bytes()).hexdigest()==SOURCE


if __name__ == '__main__':
    main(*sys.argv[1:])

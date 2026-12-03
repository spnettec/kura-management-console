"""Match exact installed R257 bytes in the stopped container to live evidence."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile

evidence = Path(sys.argv[1])
scene = (evidence / 'id').read_text().strip()
receipt = json.loads((evidence / 'retention-summary.json').read_text())
docker = ['docker','--context','orbstack']

def stopped():
    state = json.loads(subprocess.check_output([*docker,'inspect',scene]))[0]
    assert state['Id'] == scene
    assert state['State']['Status'] == 'exited' and state['State']['Pid'] == 0
    assert state['State']['OOMKilled'] is False and state['State']['ExitCode'] == 0
    return state['State']

def check(path, digest):
    raw = subprocess.check_output([*docker,'cp',f'{scene}:{path}','-'])
    with tarfile.open(fileobj=BytesIO(raw)) as archive:
        files = [item for item in archive.getmembers() if item.isfile()]
        assert len(files) == 1, path
        assert sha256(archive.extractfile(files[0]).read()).hexdigest() == digest, path
    print(digest, path)

original = stopped()
record_base = '/var/lib/kura-management-agent-admin/source-pairs/' + receipt['operation']
core_base = '/var/lib/kura-package-configure/' + receipt['core_operation']
for base, pin in ((record_base, receipt['records']), (core_base, receipt['signed_core'])):
    for name, digest in sorted(pin.items()):
        check(base + '/' + name + '.json', digest)
machine = next(row.split()[0] for row in (evidence / 'scene-create.log').read_text().splitlines()
               if row.endswith('/etc/machine-id'))
check('/etc/machine-id', machine)
check('/opt/eclipse/kura_6.0.0-SNAPSHOT_linux/bin/gen_config_ini.sh',
      receipt['loader']['incoming']['coreLoaderSha256'])
check('/usr/share/kura-management-agent/java/org.eclipse.kura.management.bridge.jar',
      receipt['loader']['incoming']['jarSha256'])
assert stopped() == original
print('Stopped container identity and 10 retained file digests match')

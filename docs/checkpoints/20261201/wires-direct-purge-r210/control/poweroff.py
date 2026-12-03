"""Power off the pinned R210 container and verify retained files while stopped."""
from pathlib import Path
import hashlib
import json
import shlex
import subprocess
import sys
import time

scene = Path(__file__).resolve().parents[1]
evidence = scene / 'evidence'
container = (evidence / 'id').read_text().strip()
docker = ['docker', '--context', 'orbstack']
phase = sys.argv[1]
assert phase in ('interrupted', 'final')
state = json.loads(subprocess.check_output(docker + ['inspect', container]))[0]
assert state['Id'] == container and state['Mounts'] == []
assert state['Config']['Labels']['org.yofc.kura.fixture'] == 'r210-wires-direct-purge'
assert state['HostConfig']['NetworkMode'] == 'none'
command = r'''
test "$(stat -c %d:%i /)" = "$(cat /srv/yofc-r210/root)"
sha256sum --status -c /srv/yofc-r210/machine.sha256
systemctl stop kura kura-management-agent-v2 kura-key-recovery
if test "$(systemctl show -p LoadState --value r210-packages)" = loaded; then
    systemctl stop r210-packages
fi
for unit in kura kura-management-agent-v2 kura-key-recovery r210-packages; do
    systemctl show -p MainPID -p InvocationID -p ActiveState "$unit"
    test "$(systemctl show -p MainPID --value "$unit")" = 0
done
'''
c = docker + ['exec', container]
subprocess.run(c + ['bash', '-ec', command], check=True)
subprocess.run(c + ['systemctl', 'poweroff', '--no-block'], check=True)

for _ in range(50):
    final = json.loads(subprocess.check_output(docker + ['inspect', '-f', '{{json .State}}', container]))
    if final['Status'] == 'exited':
        break
    time.sleep(1)
assert final['Status'] == 'exited' and final['Pid'] == 0 and not final['OOMKilled']
shutdown = subprocess.check_output(docker + ['logs', '--tail', '60', container], stderr=subprocess.STDOUT)
assert b'poweroff.target' in shutdown and b'Powering off.' in shutdown
(evidence / f'{phase}-state.json').write_text(json.dumps(final, indent=2) + '\n')
(evidence / f'{phase}-pid1.log').write_bytes(shutdown)

temp = scene / 'private' / f'{phase}-cold-check'
temp.mkdir(mode=0o700)
subprocess.run(docker + ['cp', f'{container}:/srv/yofc-r210/seed.retained', str(temp/'originals')], check=True)
rows = (temp/'originals').read_text().splitlines()[1::2]
for line in rows:
    expected, path = line.split('  ', 1)
    target = temp / 'payload'
    subprocess.run(docker + ['cp', f'{container}:{path}', str(target)], check=True)
    with target.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    assert digest == expected, path
    print(f'COLD-SHA {digest} {shlex.quote(path)}')
    target.unlink()
assert len(rows) == 10
print(f'Shutdown {phase}: {final["ExitCode"]}; originals cold-read {len(rows)}.')

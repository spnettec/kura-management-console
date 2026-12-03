from pathlib import Path
import subprocess as process
import json
import time

r = Path(__file__).resolve().parents[1]
e = r / 'evidence'
identity = (r / 'evidence/id').read_text().strip()
d = ['docker', '--context', 'orbstack']
state = json.loads(process.check_output(d + ['inspect', identity]))[0]
assert state['Id'] == identity and state['Mounts'] == []
assert state['Config']['Labels']['org.yofc.kura.fixture'] == 'r209-abplc-retention'
assert state['HostConfig']['NetworkMode'] == 'none'
g = d + ['exec', '-i', identity]
command = """set -euo pipefail
test "$(stat -c %d:%i /)" = 1048610:12986741
test "$(sha256sum /etc/machine-id | cut -d ' ' -f1)" = a291954d97dcc420f0c2bc5f8f1903c2d2642788e539e90041fde52df66d7a3b
systemctl stop kura kura-management-agent-v2 kura-key-recovery r209-packages
for unit in kura kura-management-agent-v2 kura-key-recovery r209-packages; do
    systemctl show -p MainPID -p ActiveState "$unit"
    test "$(systemctl show --value -p MainPID "$unit")" = 0
done
PYTHONPATH=/usr/local/lib/yofc-r209-peer python3 /srv/yofc-r209/peer-client.py park
systemctl stop r209-cip-peer r209-cip-proxy
systemctl show -p MainPID -p ActiveState r209-cip-peer r209-cip-proxy
"""
with (e / 'services-stopped.log').open('x') as out:
    process.run(g + ['bash', '-s'], input=command, text=True, check=True, stdout=out, stderr=process.STDOUT)
process.run(g + ['systemctl', 'poweroff', '--no-block'], check=True)
for _ in range(45):
    parked = json.loads(process.check_output(d + ['inspect', '--format', '{{json .State}}', identity]))
    if parked['Status'] == 'exited':
        break
    time.sleep(1)
assert parked['Status'] == 'exited' and parked['Pid'] == 0 and not parked['OOMKilled']
log = process.check_output(d + ['logs','--tail','70',identity], stderr=process.STDOUT)
assert b'poweroff.target' in log and b'Powering off.' in log
(e / 'parked-state.json').write_text(json.dumps(parked, indent=2) + '\n')
(e / 'pid1-shutdown.txt').write_bytes(log)
for src,dst in [('/opt/eclipse/kura/data/configuration-dispatch-journal-v1','journal-cold'),
                ('/var/lib/yofc-r209-proxy/frames.jsonl','frames-parked.jsonl'),
                ('/var/lib/yofc-r209-peer/tag-history.hst','peer-history-cold.hst')]:
    process.run(d+['cp',identity+':'+src,str(e/dst)],check=True)
assert (e/'frames-parked.jsonl').read_bytes().startswith((e/'frames-final.jsonl').read_bytes())
for p in (e/'journal-deleted-cold').rglob('*'):
    if p.is_file() and p.name != 'journal.lock':
        assert p.read_bytes() == (e/'journal-cold'/p.relative_to(e/'journal-deleted-cold')).read_bytes()
vms = json.loads(process.check_output(['orbctl','list','-f','json']))
v = next(x for x in vms if x['name']=='yofc-publication-r21-20261201')
assert (v['id'],v['state']) == ('01M8RG4NQQ4MX3X2VCGE9BRFWF','running')
assert [x['id'] for x in vms if x['state']=='running'] == [v['id']]
assert not process.check_output(['prlctl','list','-o','uuid','--no-header']).strip()
old = '55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead'
before = process.check_output(d+['inspect','--format','{{.Id}} {{.State.Status}} {{.State.StartedAt}} {{.State.Pid}}',old])
before += process.check_output(d+['exec',old,'stat','-c','root=%d:%i','/'])
before += process.check_output(['orb','-m',v['name'],'-u','root','sh','-ec','stat -c root=%d:%i /; cat /proc/sys/kernel/random/boot_id'])
assert before == (e/'protected-before').read_bytes()
(e/'protected-after.txt').write_bytes(before)
print('Normal poweroff; original R190 and R21 identities unchanged; cold read succeeded.')

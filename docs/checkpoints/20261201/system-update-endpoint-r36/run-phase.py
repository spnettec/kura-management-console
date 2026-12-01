from pathlib import Path
import json
import subprocess
import sys
import time

scene, phase, end = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
evidence, requests = scene / 'evidence', scene / 'control/requests'
broker = (evidence / 'broker-id.txt').read_text().strip()
caller = (evidence / 'caller-id.txt').read_text().strip()
request = json.loads((requests / f'{phase}.json').read_text())['metrics']
request_id, job = request['request.id'], request['job.id']
topic = f'EDC/r36-account/r36-requester/DEPLOY-V2/REPLY/{request_id}'
wire = evidence / f'{phase}-wire.log'
assert not (evidence / f'{phase}-publish.exit').exists()

def client(operation):
    return ['docker', 'exec', caller, '/bin/sh', '/r36/client.sh', operation, phase]

def frames():
    for line in wire.read_text().splitlines():
        if '\t' in line:
            topic_value, data = line.split('\t', 1)
            yield topic_value, json.loads(data)['metrics']

with wire.open('wb') as out, (evidence / f'{phase}-subscribe-errors.log').open('wb') as errors:
    sub = subprocess.Popen(client('subscribe'), stdout=out, stderr=errors)
    try:
        for _ in range(40):
            assert sub.poll() is None
            broker_log = subprocess.run(['docker', 'logs', broker], capture_output=True, text=True, check=True)
            lines = (broker_log.stdout + broker_log.stderr).splitlines()
            ack = [line for line in lines if f'Sending SUBACK to r36-sub-{phase}-{request_id}' in line]
            if ack:
                (evidence / f'{phase}-suback.txt').write_text('\n'.join(ack) + '\n')
                break
            time.sleep(.25)
        else:
            raise RuntimeError('No broker SUBACK for the exact caller subscription')
        with (evidence / f'{phase}-publish.log').open('wb') as log:
            result = subprocess.run(client('publish'), stdout=log, stderr=log, timeout=15)
        (evidence / f'{phase}-publish.exit').write_text(f'{result.returncode}\n')
        result.check_returncode()
        metric = 'dp.install.status' if phase == 'install' else 'dp.download.status'
        for _ in range(80):
            rows = list(frames())
            ack = [m for t, m in rows if t == topic]
            if ack and ack[0].get('response.code') != 200:
                raise RuntimeError(f'Request returned {ack[0].get("response.code")}')
            terminals = [m for t, m in rows if m.get('job.id') == job and m.get(metric) == end]
            required = 2 if phase == 'download' else 1
            if len(ack) == 1 and (end == 'ACK' or len(terminals) >= required):
                break
            assert sub.poll() is None
            time.sleep(.25)
        else:
            raise RuntimeError('Expected response and terminal frames not received')
    finally:
        if end == 'ACK' and sys.exc_info()[0] is None:
            (evidence / f'{phase}-observer-open.txt').write_text(request_id + '\n')
        else:
            subprocess.run(['docker', 'exec', caller, '/bin/sh', '-ec',
                'id=$(cat /r36/"$1".subscriber-pid); case "$id" in *[!0-9]*|"") exit 61;; esac; '
                'test "$(cat /proc/$id/comm)" = mosquitto_sub; kill -TERM "$id"', 'sh', phase], timeout=10)
            code = sub.wait(timeout=12)
            (evidence / f'{phase}-subscribe.exit').write_text(f'{code}\n')
print(wire.read_text(), end='')

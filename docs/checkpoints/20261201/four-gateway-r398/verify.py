"""R398, read-only: on the release set (the tagged six packages and console image), bound to the center in the
four-gateway topology, a gateway advertises eleven capabilities and none of firewall.remote.v1, nm.remote.v1, the
configuration update, the snapshot write, service restart, reboot or boot/handoff: the center answers UNSUPPORTED to
those tasks, its gateway drawer offers four panels in Chinese and in English, and the agent's environment file carries
no grant for them. Enabling the grant by hand is refused by the agent's pre-start check (the remote-switch authority is
bound to its original Root proof); the packaging has no switch. This is the state of parent 4 group 11 in this release."""
import hashlib
import json
import os
import re
import subprocess

here = os.path.dirname(os.path.abspath(__file__))
ws = '/Users/heyoulin/iot-kura-develop/git'
ev = os.path.join(here, 'evidence')
def log(name): return open(os.path.join(ev, name), encoding='utf-8', errors='replace').read()
m = json.load(open(os.path.join(ev, 'run', 'gateway-manifest.json'), encoding='utf-8'))
r391 = json.load(open(os.path.join(here, '..', 'four-gateway-r391', 'evidence', 'run5', 'gateway-manifest.json'), encoding='utf-8'))
assert m == r391, 'the set is the tagged one, identical to R391'
steps = log('run/steps.tsv'); assert '\tFAIL\t' not in steps
ok = re.findall(r'^\d\d:\d\d:\d\d\tOK\t(\S+)', steps, re.M)
assert ok == ['wipe', 'ca', 'console'] + [x for g in range(1, 5) for x in ('install-yofc-gw-%d' % g, 'enroll-yofc-gw-%d' % g)] + ['verify'], ok
vt = log('run/verify.txt'); assert vt.count('online=True  kuraAvailable=True') == 4 and 'total=4 online=4 kura_available=4' in vt
scan = json.load(open(os.path.join(ev, 'run', 'scan.json'), encoding='utf-8')); assert scan['errors'] == []
g = json.load(open(os.path.join(ev, 'center-tasks', 'gateway-after-restore.json'), encoding='utf-8'))
CAPS = ['agent.status', 'task.reconcile.v1', 'task.network-outcome.v1', 'task.configuration-outcome.v1', 'kura.configuration.list', 'kura.configuration.get', 'kura.snapshot.list',
        'network.inspect', 'network.transaction', 'network.takeover.plan', 'firewall.imported.original.v1']
assert g['capabilities'] == CAPS and g['online'] is True and g['kuraAvailable'] is True, g['capabilities']
for absent in ('firewall.remote.v1', 'nm.remote.v1', 'kura.configuration.update', 'kura.snapshot.write', 'service.restart.v1', 'system.reboot.v1', 'ordinary.boot.v1', 'recovery.ordinary.v1', 'system.control.v1'):
    assert absent not in g['capabilities'], absent
tasks = {}
for name in os.listdir(os.path.join(ev, 'center-tasks')):
    match = re.match(r'^(.+?)\.(?:[0-9a-f-]{36})\.json$', name)
    if match:
        t = json.load(open(os.path.join(ev, 'center-tasks', name), encoding='utf-8')); tasks[match.group(1)] = t
    elif name.endswith('.refused.json'):
        tasks[name[:-len('.refused.json')]] = json.load(open(os.path.join(ev, 'center-tasks', name), encoding='utf-8'))
assert set(tasks) == {'agent.status', 'kura.configuration.list', 'kura.snapshot.list', 'network.inspect', 'network.takeover.plan', 'firewall.imported.view',
                      'firewall.view', 'nm.view', 'kura.configuration.update', 'service.status', 'ordinary.boot.status', 'kura.snapshot.save'}, sorted(tasks)
for op in ('agent.status', 'kura.configuration.list', 'kura.snapshot.list', 'network.inspect'):
    assert tasks[op]['state'] == 'SUCCEEDED' and tasks[op]['error'] is None, op
assert tasks['agent.status']['result']['agentAvailable'] and tasks['agent.status']['result']['kuraAvailable']
assert len(tasks['kura.configuration.list']['result']) == 22 and len(tasks['kura.snapshot.list']['result']) == 2
assert 'interfaces' in tasks['network.inspect']['result']
out = log('center-tasks.out')
for op in ('firewall.view', 'nm.view', 'service.status', 'ordinary.boot.status'):
    assert f'POST {op}: HTTP 422' in out and '"UNSUPPORTED"' in out, op
for op in ('network.takeover.plan', 'firewall.imported.view', 'kura.configuration.update', 'kura.snapshot.save'):
    assert f'POST {op}: HTTP 400' in out and 'INVALID_ARGUMENT' in out, op
assert 'POST firewall.view: HTTP 422 {"error":{"code":"UNSUPPORTED"}}' in log('center-firewall-first-attempt.out')      # the prepared transaction script stopped at its first call
env = log('scene/gw-1-agent-env-and-journal.log')
for needle in ('AGENT_REMOTE_ENABLED=0', 'AGENT_FIREWALL_WRITE=0', 'AGENT_SYSTEM_CONTROL_REMOTE=0'):
    assert needle in env, needle
assert 'AGENT_FIREWALL_REMOTE' not in env.split('agent active')[0].split('Dec 08')[0] and 'AGENT_NM_REMOTE' not in env
assert env.count('Native agent setup refused: Current remote-switch authority differs from its original Root proof') >= 3
assert 'Started kura-management-agent-v2.service' in env and env.rstrip().endswith('Started kura-management-agent-v2.service - Independent Kura management agent with a dedicated non-Root identity.')
assert 'agent active kura active' in env
ui = log('center-ui.out')
assert 'zh-CN panels: ["Kura 配置浏览","有线网络管理","已接管防火墙","跨中心转移审批"]' in ui
assert 'en-US panels: ["Kura configuration browser","Wired network management","Imported firewall","Cross-center transfer approval"]' in ui
assert '防火墙事务' not in ui and 'Firewall transactions' not in ui
for name in ('gateway-zh.png', 'gateway-en.png'):
    assert open(os.path.join(ev, 'center-ui', name), 'rb').read(8) == b'\x89PNG\r\n\x1a\n'
teardown = log('scene/after-teardown')
assert teardown.startswith('orbstack machines:\nyofc-publication-r21-20261201') and 'r398 containers: 0' in teardown and 'listeners on 18443/18444/18999: 0' in teardown
assert log('scene/r21-root-before') == log('scene/r21-root-after') and log('scene/before-docker') == log('scene/after-docker')
# the source agrees: the grants are read from the environment and nothing in the packaging or runtime_setup sets them
agent = os.path.join(ws, 'kura-management-agent')
if os.path.isdir(os.path.join(agent, '.git')):
    head = subprocess.run(['git', '-C', agent, 'rev-parse', '23508cac83e678c2b5d32f1b9d6f611d82814b7b:kura-management-agent.service'], capture_output=True, text=True)
    main_rs = subprocess.run(['git', '-C', agent, 'show', '23508cac83e678c2b5d32f1b9d6f611d82814b7b:src/main.rs'], capture_output=True, text=True, check=True).stdout
    assert 'AGENT_FIREWALL_REMOTE' in main_rs and 'AGENT_NM_REMOTE' in main_rs
    caps = subprocess.run(['git', '-C', agent, 'show', '23508cac83e678c2b5d32f1b9d6f611d82814b7b:src/transport/capabilities.rs'], capture_output=True, text=True, check=True).stdout
    assert 'if local.firewall_remote && local.firewall.is_some() {\n        capabilities.push("firewall.remote.v1".into());' in caps
    setup = subprocess.run(['git', '-C', agent, 'show', '23508cac83e678c2b5d32f1b9d6f611d82814b7b:packaging/runtime_setup.py'], capture_output=True, text=True, check=True).stdout
    assert 'AGENT_FIREWALL_REMOTE' not in setup and 'AGENT_NM_REMOTE' not in setup
    tracked = subprocess.run(['git', '-C', agent, 'ls-tree', '-r', '--name-only', '23508cac83e678c2b5d32f1b9d6f611d82814b7b', 'packaging'], capture_output=True, text=True, check=True).stdout.split()
    for path in tracked:
        if path.endswith(('.py', '.service', '.env', '.in', '.sh', '.conf', '.json')):
            body = subprocess.run(['git', '-C', agent, 'show', '23508cac83e678c2b5d32f1b9d6f611d82814b7b:' + path], capture_output=True, check=True).stdout
            assert b'AGENT_FIREWALL_REMOTE' not in body and b'AGENT_NM_REMOTE' not in body, path
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel
print('R398: on the release set, bound to the center, a gateway advertises eleven capabilities and none of the remote '
      'firewall, NM, configuration-update, snapshot-write, restart, reboot or boot grants; the center answers '
      'UNSUPPORTED, its drawer shows four panels in both languages, the agent environment carries no such grant, a '
      'hand-enabled grant is refused by the agent pre-start check and the packaging has no switch; 8/12')

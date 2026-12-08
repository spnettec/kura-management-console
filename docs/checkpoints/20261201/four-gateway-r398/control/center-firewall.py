#!/usr/bin/env python3
"""R398: the management center's own firewall transactions on a bound gateway (parent 4, group 11): read the confirmed
values, prepare a candidate (one more open inbound port), re-read until the new management connection is verified,
confirm, read the kernel on the gateway, then a candidate that would cut the management channel (output policy drop),
then restore the original candidate. Every task's final state and result is written under --out. Read-only on the host
apart from the center's task API; the gateway is only read (iptables, agent unit).
Usage: center-firewall.py --root <E2E_ROOT> --gateway yofc-gw-1 --out <dir>
"""
import argparse, http.cookiejar, json, os, ssl, subprocess, sys, time, urllib.error, urllib.request, uuid
from pathlib import Path

p = argparse.ArgumentParser(); p.add_argument('--root', required=True); p.add_argument('--gateway', required=True); p.add_argument('--out', required=True)
a = p.parse_args(); root = Path(a.root); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
origin = os.environ.get('CONSOLE_ORIGIN', 'https://localhost:18443')
ctx = ssl.create_default_context(cafile=str(root / 'pki' / 'server-ca.pem'))
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()), urllib.request.HTTPSHandler(context=ctx))
csrf = ''
def call(method, path, payload=None):
    req = urllib.request.Request(origin + path, method=method); req.add_header('Origin', origin); req.add_header('Content-Type', 'application/json')
    if csrf: req.add_header('X-CSRF-Token', csrf)
    data = json.dumps(payload).encode() if payload is not None else None
    try:
        with opener.open(req, data=data, timeout=30) as r: return r.status, r.read()
    except urllib.error.HTTPError as e: return e.code, e.read()
st, body = call('POST', '/api/v1/auth/login', {'username': os.environ.get('ADMIN_USER', 'admin'), 'password': os.environ['CONSOLE_PASSWORD']})
assert st == 200, (st, body[:200]); csrf = json.loads(body)['csrf']
log = open(out / 'center-firewall.log', 'w')
def say(*xs): print(*xs); print(*xs, file=log, flush=True)
def save(name, value): (out / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
def gw_read(cmd): return subprocess.run(['orb', 'run', '-m', a.gateway, '-u', 'root', 'bash', '-c', cmd], capture_output=True, text=True, timeout=60).stdout
def kernel(tag):
    text = gw_read('iptables -S | grep -c -- "--dport 5398"; iptables -S OUTPUT | head -3; iptables -S input-kura | grep -c ACCEPT; systemctl is-active kura-management-agent-v2')
    say(f'kernel on {a.gateway} ({tag}):', ' '.join(text.split())); save(f'kernel-{tag}.txt', text.splitlines()); return text.split()
def online():
    st, body = call('GET', '/api/v1/gateways/' + a.gateway); g = json.loads(body); say(f'gateway {a.gateway}: online={g.get("online")} kuraAvailable={g.get("kuraAvailable")}'); return g
def task(op, extra, timeout=150):
    payload = {'operation': op, 'idempotencyKey': str(uuid.uuid4()), **extra}
    st, body = call('POST', '/api/v1/gateways/' + a.gateway + '/tasks', payload)
    say(f'POST {op}: HTTP {st} {body[:160].decode("utf-8", "replace")}')
    if st not in (200, 201, 202): save(op + '.refused.json', {'status': st, 'body': body.decode("utf-8", "replace")}); return None
    tid = json.loads(body)['id']; t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        st, body = call('GET', '/api/v1/tasks/' + tid); t = json.loads(body); last = t
        if t.get('state') not in ('QUEUED', 'RUNNING', 'ACCEPTED'): break
        time.sleep(0.5)
    say(f'task {tid} {op}: state={last.get("state")} error={last.get("error")} after {time.time() - t0:.1f}s')
    save(op + '.' + tid + '.json', last); return last
def view(tag):
    t = task('firewall.view', {}); assert t and t['state'] == 'SUCCEEDED', t
    v = t['result']; say(f'view ({tag}): revision={v["revision"]} initialized={v["initialized"]} projectable={v["projectable"]} writeEnabled={v["writeEnabled"]} confirmationReady={v["confirmationReady"]} sourceDigest={v["sourceDigest"][:12]} input rows={len(v["candidate"]["input"]) if v.get("candidate") else None} transaction={(v.get("transaction") or {}).get("state")}')
    return v
PORT = 5398
g0 = online(); kernel('before')
v1 = view('1-initial')
c1 = v1['candidate']; assert c1 and v1['writeEnabled']
cand_a = json.loads(json.dumps(c1)); cand_a['input'].append({'family': 'ipv4', 'protocol': 'tcp', 'ports': {'first': PORT, 'last': PORT}})
assert not any(r['ports']['first'] == PORT for r in c1['input'])
r = task('firewall.prepare', {'firewallChange': {'expectedRevision': v1['revision'], 'sourceDigest': v1['sourceDigest'], 'confirmSeconds': 150, 'candidate': cand_a}})
assert r['state'] == 'SUCCEEDED', r; plan = r['result']; assert plan['state'] == 'WAIT_CONFIRM' and plan['confirmationToken'], plan
kernel('after-prepare-a')
t0 = time.time(); v2 = None
while time.time() - t0 < 120:
    v2 = view('2-after-prepare-a')
    if v2['confirmationReady']: break
    time.sleep(3)
assert v2['confirmationReady'], 'the new management connection was not verified after the candidate was applied'
r = task('firewall.confirm', {'firewallAction': {'transactionId': plan['id'], 'confirmationToken': plan['confirmationToken']}})
assert r['state'] == 'SUCCEEDED' and r['result']['state'] == 'COMMITTED', r
say('confirm result:', {k: r['result'].get(k) for k in ('state', 'newManagementConnectionVerified', 'revision')})
k = kernel('after-confirm-a'); assert k[0] == '1', k
online()
v3 = view('3-after-confirm-a'); assert any(x['ports']['first'] == PORT for x in v3['candidate']['input']) and v3['revision'] > v1['revision']
# ---- a candidate that would cut the management channel: drop every outbound connection (the Agent connects to the center)
cand_b = json.loads(json.dumps(v3['candidate'])); cand_b['ipv4']['outputPolicy'] = 'drop'; cand_b['ipv6']['outputPolicy'] = 'drop'
rb = task('firewall.prepare', {'firewallChange': {'expectedRevision': v3['revision'], 'sourceDigest': v3['sourceDigest'], 'confirmSeconds': 60, 'candidate': cand_b}})
save('prepare-b.outcome.json', rb)
if rb is None or rb['state'] != 'SUCCEEDED':
    say('candidate B (output policy drop) was REFUSED at prepare:', (rb or {}).get('error'))
else:
    pb = rb['result']; say('candidate B was applied temporarily:', pb['state'])
    kernel('after-prepare-b'); online()
    t0 = time.time(); v4 = None
    while time.time() - t0 < 150:
        v4 = view('4-during-b'); online()
        if (v4.get('transaction') or {}).get('state') in ('ROLLED_BACK', 'COMMITTED'): break
        time.sleep(5)
    say('transaction after the window:', (v4.get('transaction') or {}).get('state'), 'confirmationReady', v4['confirmationReady'])
    assert (v4.get('transaction') or {}).get('state') == 'ROLLED_BACK', v4.get('transaction')
k = kernel('after-b'); assert k[0] == '1' and 'ACCEPT' in ' '.join(k[1:3]), k
online()
# ---- restore the original candidate
v5 = view('5-before-restore')
r = task('firewall.prepare', {'firewallChange': {'expectedRevision': v5['revision'], 'sourceDigest': v5['sourceDigest'], 'confirmSeconds': 150, 'candidate': c1}})
assert r['state'] == 'SUCCEEDED', r; plan2 = r['result']
t0 = time.time()
while time.time() - t0 < 120:
    v6 = view('6-after-prepare-restore')
    if v6['confirmationReady']: break
    time.sleep(3)
assert v6['confirmationReady']
r = task('firewall.rollback', {'firewallAction': {'transactionId': plan2['id'], 'confirmationToken': plan2['confirmationToken']}}) if os.environ.get('R398_ROLLBACK_INSTEAD') else None
if r is None:
    r = task('firewall.confirm', {'firewallAction': {'transactionId': plan2['id'], 'confirmationToken': plan2['confirmationToken']}})
    assert r['state'] == 'SUCCEEDED' and r['result']['state'] == 'COMMITTED', r
else:
    assert r['state'] == 'SUCCEEDED' and r['result']['state'] == 'ROLLED_BACK', r
k = kernel('after-restore'); assert k[0] == '0', k
v7 = view('7-final'); assert v7['candidate'] == c1, 'the restored candidate differs from the original'
online()
say('RESULT PASS: prepare/confirm/restore through the center; the channel-cutting candidate', 'was refused' if rb is None or rb['state'] != 'SUCCEEDED' else 'was rolled back after its window')

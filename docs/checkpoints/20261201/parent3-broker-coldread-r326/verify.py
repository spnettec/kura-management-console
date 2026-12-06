#!/usr/bin/env python3
"""R326 (read-only cold read): which privileged-broker files of the release Core deb (a04b2f5) are byte-identical to a
file digest recorded in an earlier receipt, and which changed since the per-broker verification rounds."""
import glob, hashlib, io, json, os, re, subprocess, tarfile
here = os.path.dirname(os.path.abspath(__file__))
root = '/Users/heyoulin/iot-kura-develop/git'
inp = json.load(open(os.path.join(here, 'evidence/input.json')))
deb = os.path.join(inp['core']['debBase'], inp['core']['deb'])
assert hashlib.sha256(open(deb, 'rb').read()).hexdigest() == inp['core']['sha256']
data = subprocess.run(['ar', 'p', deb, 'data.tar.gz'], capture_output=True, check=True).stdout
release = {}
with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as tf:
    for m in tf.getmembers():
        if m.isfile(): release['./' + m.name.lstrip('./')] = hashlib.sha256(tf.extractfile(m).read()).hexdigest()
digests = {}
def walk(o, f):
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, str) and re.fullmatch(r'[0-9a-f]{64}', v): digests.setdefault(v, set()).add(f)
            else: walk(v, f)
    elif isinstance(o, list):
        for v in o: walk(v, f)
for f in sorted(glob.glob(os.path.join(root, 'kura-management-console/docs/**/*.json'), recursive=True)):
    try: walk(json.load(open(f)), os.path.relpath(f, os.path.join(root, 'kura-management-console/docs')))
    except Exception: pass
rows = [l.split('\t') for l in open(os.path.join(here, 'evidence/broker-files.tsv')).read().splitlines()[1:]]
assert len(rows) == 60
summary = {}
for broker, path, sha, prior in rows:
    assert release['./' + path] == sha, path
    assert bool(prior) == bool(digests.get(sha)), path
    if prior: assert prior in digests[sha]
    s = summary.setdefault(broker, [0, 0]); s[1] += 1; s[0] += 1 if prior else 0
expected = {'bind': (0, 8), 'command': (1, 3), 'dhcp': (0, 8), 'firewall-publish': (2, 3), 'firewall-tables': (3, 4), 'icmp': (0, 2),
            'journal-export': (1, 3), 'generation-proof': (0, 2), 'modem-driver': (1, 3), 'modem-reset': (0, 3), 'ownership-markers': (2, 3),
            'clock': (4, 9), 'reboot': (1, 2), 'shared-base': (1, 7)}
assert {k: tuple(v) for k, v in summary.items()} == expected, summary
for base in ('kura_clock_broker.py', 'kura_reboot_broker.py', 'kura_reboot_protocol.py', 'kura_journal_export.py'):
    assert not [r for r in rows if r[0] == 'shared-base' and r[1].endswith('/' + base)][0][3], base
print('R326 cold read: of 60 privileged-broker files in the release Core deb, 16 are byte-identical to an earlier receipt and 44 changed; '
      'the shared broker base (clock/reboot/journal) changed for every broker; 5/12')

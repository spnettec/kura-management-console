"""Cold-check the R270 yofc-runtime install, purge, absent cold restart and retained reinstall."""
import json, re
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
exits = dict(l.split('\t') for l in text('r270-exit-codes.tsv').splitlines())
assert {k: v for k, v in exits.items() if v != '0'} == {'installed-payload-check': '127', 'installed-payload-check-2': '1'}
assert text('r270-runtime-lineage').startswith('b48f7ead90ca399b47077d9306ccd26bcd7a95ba ')
assert '-Dpackage.revision=270' in text('r270-build.command') and 'kura-yofc-runtime-r270.deb' in text('r270-deb-sha256s.txt')
version = 'installed 1.0.0~git20261204141751.b48f7ea-270'
first = text('r270-installed-payload-check-3.log'); again = text('r270-reinstalled-payload-check.log')
assert version in first and version in again and 'payload-entries 13' in first and 'payload-entries 13' in again
payload = lambda t: sorted((l.split()[1], l.split()[2]) for l in t.splitlines() if l.startswith('PAYLOAD') and len(l.split()) == 3)
assert payload(first) == payload(again) and len(payload(first)) == 4
for step in ('staged-runtime','installed-payload','installed-main','purge-direct','purged-main','cold-absent-check','cold-absent-main','reinstall-retained','reinstalled-main','final-material','park','cold-material','protected-after'):
    assert exits[step] == '0', step
for m in ('installed-main','purged-main','cold-absent-main','reinstalled-main'):
    t = text(f'r270-{m}.log'); assert 'Uid:\t993\t993\t993\t993' in t and 'CapEff:\t0000000000000400' in t and 'NoNewPrivs:\t1' in t and 'Java Main' in t and 'Recovery HTTPS 200' in t, m
assert 'purged' in text('r270-purge-direct.log')
cold = text('r270-cold-absent-check.log'); assert 'PID1 started' in cold and 'MainPID=646' in cold
final = text('r270-final-material.log'); rows = {l.split(' ', 2)[2].strip(): l.split(' ', 2)[1] for l in final.splitlines() if l.startswith('SHA ')}
assert len(rows) == 9 and len([p for p in rows if 'yofc-runtime' in p]) == 4 and len([p for p in rows if 'snapshots/' in p]) == 3
assert all(l.startswith('SHA ') or (l.startswith('sha256sum: ') and l.endswith('Is a directory')) or l.startswith(version) or not l.strip() for l in final.splitlines())  # dpkg -L lists directories without a trailing slash
assert '/etc/machine-id' in rows and '/srv/yofc-r270/runtime.deb' in rows
cold_rows = text('r270-cold-material.log').splitlines(); assert cold_rows[0].endswith(' exited 0 false []') and len(cold_rows) == 10
assert {l.split(' ', 1)[1].strip(): l.split(' ', 1)[0] for l in cold_rows[1:]} == rows
assert text('r270-protected-before.log') == text('r270-protected-after.log')
other = text('r270-other-protected-state').splitlines(); assert other[1].startswith('5fbb47f13ab5fc89f38acfb0a924243cb977c299e74dbfdce69d1ee91446dc27 running 665273 ')
assert text('r270-only-running-test-vm').split()[:2] == ['yofc-publication-r21-20261201', 'running']
print('R270: yofc-runtime installed (13 entries, 4 files), purged cleanly, absent across a PID 1 restart, reinstalled with identical payload; 9 cold-verified files; legal Main at every step')

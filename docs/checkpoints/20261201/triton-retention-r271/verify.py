"""Cold-check the R271 kura-triton install, purge, absent cold restart and retained reinstall."""
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
exits = dict(l.split('\t') for l in text('r271-exit-codes.tsv').splitlines())
assert set(exits.values()) == {'0'} and {'installed','installed-payload-check','purge-direct','cold-absent-check','reinstall-retained','reinstalled-payload-check','final-material','park','cold-material','protected-after'} < set(exits)
assert text('r271-triton-lineage').startswith('7642e95') and '-Dpackage.revision=271' in text('r271-build.command')
version = 'installed 2.0.0~git20261204142426.7642e95-271'
first = text('r271-installed-payload-check.log'); again = text('r271-reinstalled-payload-check.log')
payload = lambda t: sorted((l.split()[1], l.split()[2]) for l in t.splitlines() if l.startswith('PAYLOAD') and len(l.split()) == 3)
assert version in first and version in again and payload(first) == payload(again) and len(payload(first)) == 4
assert any('siblings/triton/6s/org.eclipse.kura.ai.triton.server-2.0.0-SNAPSHOT.jar' in p[1] for p in payload(first))
for m in ('installed-main','purged-main','cold-absent-main','reinstalled-main'):
    t = text(f'r271-{m}.log'); assert 'Uid:\t993\t993\t993\t993' in t and 'CapEff:\t0000000000000400' in t and 'NoNewPrivs:\t1' in t and 'Java Main' in t and 'Recovery HTTPS 200' in t, m
assert 'purged' in text('r271-purge-direct.log') and 'PID1 started' in text('r271-cold-absent-check.log')
final = text('r271-final-material.log'); rows = {l.split(' ', 2)[2].strip(): l.split(' ', 2)[1] for l in final.splitlines() if l.startswith('SHA ')}
assert len(rows) == 9 and version in final and len([p for p in rows if 'snapshots/' in p]) == 3 and '/srv/yofc-r271/triton.deb' in rows
cold = text('r271-cold-material.log').splitlines(); assert cold[0].endswith(' exited 0 false []') and len(cold) == 10
assert {l.split(' ', 1)[1].strip(): l.split(' ', 1)[0] for l in cold[1:]} == rows
assert text('r271-protected-before.log') == text('r271-protected-after.log')
assert text('r271-other-protected-state').splitlines()[1].startswith('5fbb47f13ab5fc89f38acfb0a924243cb977c299e74dbfdce69d1ee91446dc27 running 665273 ')
assert text('r271-only-running-test-vm').split()[:2] == ['yofc-publication-r21-20261201', 'running']
print('R271: kura-triton installed (4 files), purged cleanly, absent across a PID 1 restart, reinstalled with identical payload; 9 cold-verified files; legal Main at every step; zero harness errors')

"""Cold-check R290: a taken-over OrbStack gateway recovers legally across a real Linux boot."""
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
exits = dict(l.split('\t') for l in text('r290-exit-codes.tsv').splitlines() if '\t' in l)
for name in ('boot-owned-state', 'firewall-boot-state', 'reboot-stop', 'reboot-start', 'cold-observe', 'owned-cold-main', 'owned-cold-policy', 'boot-sequence', 'final-state', 'park'):
    assert exits[name] == '0', name
# Before the staging step the owned gateway refused its ordinary start on the first real boot.
refusal = text('r290-boot-refusal.log')
assert 'Core cold boot requires original firewall restore and rebind' in refusal and 'kura.service: Skipped' not in refusal
owned = text('r290-boot-owned-state.log'); assert 'inactive active active' in owned and '"state":"COMMITTED"' in owned
prep = text('r290-prepare-cold.log')
for needle in ('"chains":58', '"rules":120', '"requiresExternalBaseline":true', 'Original same-epoch restore exit 1', 'independently restored shared firewall declarations differ from the original baseline',
               'enabled enabled enabled enabled', 'Staged next boot with committed operation 126d233b-cde8-4abe-8052-5cadbba026c1'):
    assert needle in prep, needle
cold = text('r290-cold-observe.log')
for needle in ('new-boot', 'same-root', 'Id=kura-management-nm-firewall-boot.service ActiveState=active', 'Id=kura.service ActiveState=active',
               '"state":"REBOUND"', 'refused=0 handover-refused=0'):
    assert needle in cold, needle
seq = text('r290-boot-sequence.log')
assert seq.index('Finished kura-management-nm-firewall-boot.service') < seq.index('"state":"REBOUND"') < seq.index('Started kura.service')
assert 'kura-management-nm-firewall-boot.service enabled active' in seq
main = text('r290-owned-cold-main.log')
for needle in ('Root 1048772:257', 'Uid:\t999\t999\t999\t999', 'CapEff:\t0000000000000400', 'NoNewPrivs:\t1', 'Java Main 1098 lease /run/kura-key-service/writers/lease.lock', 'Recovery HTTPS 200'):
    assert needle in main, needle
policy = text('r290-owned-cold-policy.log'); assert 'handover-refused=0 fw-fail=0 startup-refused=0' in policy
final = text('r290-final-state.log')
for needle in ('boot-owned 5ac80099-73a3-46ff-bd31-b8fc9c3babfc boot-now 6314ac3f-2620-48d2-83d9-32ccc5983a26 boot-takeover 28e53d29-53a2-43ff-bafc-a96c231a0637',
               'Root 1048772:257', 'kura-management-agent 0.1.0~r289.017f799-1', 'audit-clean', 'MainPID=1098', '126d233b-cde8-4abe-8052-5cadbba026c1'):
    assert needle in final, needle
assert text('r290-protected-after.log').splitlines()[0].startswith('55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead running 29706 ')
print('R290: after the formal takeover the owned OrbStack gateway refused an unstaged cold boot, then - with the companion boot unit enabled - '
      'restored the commissioned firewall, rebound and started an owned, legal Kura Main across a real Linux boot with zero refusals')

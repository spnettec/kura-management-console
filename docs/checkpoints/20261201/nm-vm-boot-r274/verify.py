"""Cold-check the R274 ordinary-mode dual-WAN policy across a real Linux boot."""
import json
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
exits = dict(l.split('\t') for l in text('r274-exit-codes.tsv').splitlines())
harness_errors = {'stage','install','install-2','install-3','install-4','fixture','policy-before','fixture-2','policy-before-2','fixture-3','policy-before-3','routes-primary','probe-primary','routes-backup','probe-backup','routes-recovered','probe-recovered','routes-backup-2','probe-backup-2','probe-recovered-3','relinks','profiles-auto','policy-restored','routes-after-boot','probe-after-boot','profiles-auto-2','policy-restored-2'}
product_observations = {'policy-after-boot','policy-restored-3','routes-after-boot-2','probe-boot-primary','routes-boot-backup','probe-boot-backup','routes-boot-recovered','probe-boot-recovered','readback-cmp','policy-after-reapply'}
failed = {k for k, v in exits.items() if v != '0'}
assert failed == harness_errors | product_observations, failed ^ (harness_errors | product_observations)
for step in ('create','deps','stage-2','install-5','fixture-4','rest-before','policy-before-4','main-before','routes-primary-2','probe-primary-2','routes-backup-fixture','probe-backup-3','routes-recovered-3','probe-recovered-4','reboot-stop','reboot-start','boot-after','main-after','relinks-2','nm-manage','rest-after','rest-reapply','final-state','park'):
    assert exits[step] == '0', step
install = text('r274-install-5.log'); assert 'PACKAGE-PAIR core=8a029dc64d16192916eb00c934730c3b4d7b' in install and 'PACKAGE-SET 8a029dc64d16192916eb00c934730c3b4d7b4d51fc7258d64be405f6576ce9a3 7730505c' in install and 'agent=7730505c' in install and 'PACKAGE-PAYLOAD kura-networking verified=10' in install
assert '"state": "APPLIED"' in install and '== install done ==' in install
verified = lambda name: sum(1 for l in text(name).splitlines() if l.startswith('{') and json.loads(l).get('echoVerified'))
assert verified('r274-probe-primary-2.log') == verified('r274-probe-backup-3.log') == verified('r274-probe-recovered-4.log') == 2
before = text('r274-policy-before-4.log'); assert before.count('-j MASQUERADE') == 4
after = text('r274-boot-after.log'); assert 'boot id changed: 9262fa2c-11c1-47bd-8113-855aea577fba -> 4a6acc73-0335-405b-bf2c-a5de6a725f06' in after
assert 'active active active' in after and 'no y274 links after boot' in after and after.count(': OK') == 3
main = text('r274-main-after.log'); assert 'Java Main' in main and 'Recovery HTTPS 200' in main and 'NoNewPrivs:	1' in main
manage = text('r274-nm-manage.log'); assert manage.count(':activated') == 3 and 'original profile UUIDs re-activated after link rebuild' in manage
for name in ('r274-policy-restored-3.log','r274-policy-after-reapply.log'):
    assert 'No chain/target/match by that name' in text(name)
diag = text('r274-conflict-diagnosis.log')  # the helper's CONFLICT line lives in the VM journal (instance kura-firewall-publish@1-1017-999)
assert '(no unit runs kura_firewall_boot.py)' in diag and ':INPUT DROP [0:0]' in diag and '-P INPUT ACCEPT' in diag and '"bootId": "9262fa2c-11c1-47bd-8113-855aea577fba"' in diag
final = text('r274-final-state.log'); assert 'audit-clean' in final and '4a6acc73-0335-405b-bf2c-a5de6a725f06' in final
assert text('r274-protected-after.log').splitlines()[0].startswith('55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead running 29706 ')
assert text('r274-only-running-test-vm').split()[:2] == ['yofc-publication-r21-20261201', 'running']
print('R274: formal install + dual-stack dual-WAN verified before reboot (6 exchanges); real Linux boot changed the boot id; '
      'profiles and routes restored after link rebuild; kernel NAT/forward policy NOT restored - publication refused with CONFLICT (managed rule 1 missing) with no ordinary-mode boot restore; operator re-apply refused too')

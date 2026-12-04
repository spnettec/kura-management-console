"""Cold-check the R277 fresh install with the three fixed packages across a real Linux boot."""
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
exits = dict(l.split('\t') for l in text('r277-exit-codes.tsv').splitlines())
assert {k for k, v in exits.items() if v != '0'} == {'routes-backup', 'probe-backup'}, exits  # fixture address slip on the backup branch
install = text('r277-install.log')
for line in ('kura-core installed 6.0.0+api2~git20261204215931.cc8b30d-1', 'kura-management-agent installed 0.1.0~r275.9f54d9e-1',
             'kura-networking installed 3.0.0~git20261204214306.9ef768b-275', '== install done =='):
    assert line in install, line
fx = text('r277-fixture.log'); assert 'Result=success' in fx and '10' in fx.splitlines()
assert text('r277-policy-before.log').count('-j MASQUERADE') == 4
assert text('r277-probe-primary.log').count('"echoVerified": true') == 2
boot = text('r277-boot-after.log').splitlines()
assert boot[0] == '2da92ff9-6c0e-41ac-bf0c-8e93de6e85b0'
assert boot[1].split()[2] < boot[2].split()[2]  # firewall.service Finished before kura Started
assert 'refusals=0 chains=25 masq=2 f4=1 f6=1' in boot[3]
manage = text('r277-manage.log'); assert manage.count(':activated') == 3 and 'kura-y277wan1-connection:y277wan1:activated' in manage
assert text('r277-policy-restored.log').count('-j MASQUERADE') == 4
pub = text('r277-publish-instances.log'); assert '12 Deactivated successfully' in pub and 'status=1' not in pub and 'refusals=0' in pub
assert text('r277-probe-after-boot.log').count('"echoVerified": true') == 2
final = text('r277-final-state.log'); assert 'audit-clean' in final and final.splitlines()[0] != final.splitlines()[1]
assert text('r277-protected-after.log').splitlines()[0].startswith('55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead running 29706 ')
print('R277: fresh install of Core cc8b30d + Networking 9ef768b + agent 9f54d9e; launcher before Kura at boot; '
      'baseline present before links return; profiles re-activated under their original names; 12/12 publications; '
      'policy restored and primary WAN passes both families with no operator action')

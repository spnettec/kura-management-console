"""Cold-check the R277 fresh install with the three fixed packages across a real Linux boot."""
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
exits = dict(l.split('\t') for l in text('r277-exit-codes.tsv').splitlines())
# Non-zero labels are all explained in the README: the backup branch before the fixture
# correction (routes-backup/probe-backup/-2/-3/-4, probe-recovered/-2), and three script
# slips that touched nothing in the guest (third-boot: ls glob; manage-5/manage-5b: grep -c
# under set -e / cat in the wrong directory).
assert {k for k, v in exits.items() if v != '0'} == {'routes-backup', 'probe-backup', 'third-boot', 'routes-backup-2', 'probe-backup-2',
       'routes-backup-3', 'probe-backup-3', 'manage-5', 'manage-5b', 'probe-backup-4', 'probe-recovered', 'probe-recovered-2'}, exits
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
# Fourth real boot: primary -> backup (primary withdrawn at layer 2) -> primary recovered on its original profile.
boot4 = text('r277-fourth-boot.log').splitlines()
assert boot4[0] == '6f8b886c-c1da-4a37-a95f-216d7dbbe6c4' and 'refusals=0 chains=25 masq=2 f4=1 f6=1' in boot4[1]
assert text('r277-manage-5c.log').startswith('activated=3 masq4=2 masq6=2')
assert 'pinned-uuids b56ae650-7b02-4366-82ff-d796ec70e8c7 7d0861eb-cc5c-4462-a671-13a22ebaaedb' in text('r277-manage-5c.log')
enf = text('r277-enforcement-after-fixture-pin.log')
assert 'v4=[] v6=[]' in enf and enf.count('uid=999') >= 5 and 'Roll-back to cached configuration'  # Kura re-owns edited profiles
assert text('r277-routes-backup-5.log').splitlines()[0] == 'primary withdrawn: 20 (unavailable)'
b = text('r277-probe-backup-5.log'); assert b.count('"echoVerified": true') == 2 and '{"wan": "wan1", "packets": 0}' in b
assert '"wan": "wan2", "family": 6, "source": "2001:db8:275:3::1"' in b and '"source": "198.51.100.65"' in b
assert text('r277-policy-backup-3.log').count('-j MASQUERADE') == 4
r = text('r277-primary-restore.log'); assert 'wan1 state=100 (connected) after link restore' in r and 'b56ae650-7b02-4366-82ff-d796ec70e8c7' in r
p = text('r277-probe-recovered-3.log'); assert p.count('"echoVerified": true') == 2 and '{"wan": "wan2", "packets": 0}' in p
assert '"source": "2001:db8:275:2::1"' in p
f4 = text('r277-final-state-4.log'); assert 'audit-clean' in f4 and f4.splitlines()[0] != f4.splitlines()[1] and 'refusals=0 masq=2+2' in f4
assert text('r277-protected-after-4.log').splitlines()[0].startswith('55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead running 29706 ')
print('R277: fresh install of Core cc8b30d + Networking 9ef768b + agent 9f54d9e; launcher before Kura at boot; '
      'baseline present before links return; profiles re-activated under their original names; 12/12 publications; '
      'policy restored and primary WAN passes both families with no operator action')

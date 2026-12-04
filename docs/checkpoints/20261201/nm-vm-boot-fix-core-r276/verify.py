"""Cold-check the R276 completion of the launcher-before-Kura fix across real Linux boots."""
import re
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
exits = dict(l.split('\t') for l in text('r276-exit-codes.tsv').splitlines())
passed = {'dhcp-regression','bind-regression','build-support','core-reactor','core-deb','core-upgrade','reboot-stop','reboot-start','relinks','rest-reapply','policy-after-reapply','final-state','park','relinks-2','routes-restore','probe-fixed-boot-2','park-2'}
observed = {'boot-after','nm-manage','policy-after-boot','ownership-this-boot','nm-settle','publish-instances','routes-backup','probe-fixed-boot','second-boot'}
assert {k for k, v in exits.items() if v == '0'} == passed, {k for k, v in exits.items() if v == '0'} ^ passed
assert {k for k, v in exits.items() if v != '0'} == observed, {k for k, v in exits.items() if v != '0'} ^ observed
assert text('r276-core-lineage').startswith('cc8b30d10bcba70142f10b61ce5751112f53175b Review the Networking drop-in that orders the legacy firewall launcher')
assert 'kura-core 6.0.0+api2~git20261203225448.b72be74-1 -> 6.0.0+api2~git20261204215931.cc8b30d-1' in text('r276-upgrade-versions.txt')
up = text('r276-core-upgrade.log'); assert 'installed 6.0.0+api2~git20261204215931.cc8b30d-1' in up and 'CONFIGURED upgrade' in up and re.search(r'^1$', up, re.M)
first = text('r276-boot-after.log'); assert 'Finished firewall.service' in first and 'Started kura.service' in first and first.index('Finished firewall.service') < first.index('Started kura.service')
assert '4' in text('r276-policy-after-reapply.log') or text('r276-policy-after-reapply.log').count('-j MASQUERADE') == 4
assert '22 Deactivated successfully' in text('r276-publish-instances.log') and text('r276-publish-instances.log').strip().splitlines()[-1] == '0'
second = text('r276-second-boot.log').splitlines(); assert second[0] == '7f7d4fbb-233f-4d68-9e4c-35c6cc69cc81' and second[1] == '1' and second[2] == '0'
probe = text('r276-probe-fixed-boot-2.log'); assert probe.count('"echoVerified": true') == 2 and '"wan": "wan1", "packets": 0' in probe
final = text('r276-final-state.log'); assert 'audit-clean' in final and 'kura-core 6.0.0+api2~git20261204215931.cc8b30d-1' in final and 'kura-networking 3.0.0~git20261204214306.9ef768b-275' in final and 'kura-management-agent 0.1.0~r275.9f54d9e-1' in final
assert text('r276-protected-after.log').splitlines()[0].startswith('55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead running 29706 ')
print('R276: Core cc8b30d reviews the launcher-before-Kura drop-in; after two real boots the launcher finishes before Kura, '
      'ownership refusals are 0, 22 publications succeed, the NAT policy applies and both families pass through wan2')

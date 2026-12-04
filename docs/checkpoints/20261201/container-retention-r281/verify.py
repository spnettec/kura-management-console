"""Cold-check R281: kura-container formal install with its ContainerInstance factory, direct purge, package-absent cold start and retained reinstall."""
import json
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
exits = dict(l.split('\t') for l in text('r281-exit-codes.tsv').splitlines())
assert exits and all(v == '0' for v in exits.values()), exits
install = text('r281-install.log')
for line in ('kura-core installed 6.0.0+api2~git20261204215931.cc8b30d-1', 'kura-management-agent installed 0.1.0~r275.9f54d9e-1', '== install done =='):
    assert line in install, line
assert text('r281-container-lineage').startswith('Container f5e7571909a134ccccd4a4531e207114ec8b20eb')
assert text('r281-deb-sha256s.txt').split()[0] == '3aa9d7fa526975221485370eb3e3f437abb7739e6e42dcce7656edf55e0f22ae'
staged = text('r281-staged-container.log')
for line in ('Version: 3.0.0~git20261204232518.f5e7571-281', 'container.deb: OK'):
    assert line in staged, line
def payload(name):
    return sorted(tuple(l[len('PAYLOAD'):].split(None, 1)) for l in text(name).splitlines() if l.startswith('PAYLOAD'))
first = payload('r281-installed-payload-check.log'); assert len(first) == 5 and payload('r281-reinstalled-payload-check.log') == first
def factories(name):
    row = json.loads(text(name).splitlines()[-1]); return row['factories']['containerInstance'], row['totalFactoryOcds']
assert factories('r281-factories-installed.log') == (True, 25)
assert factories('r281-factories-absent.log') == (False, 24)
assert factories('r281-factories-absent-cold.log') == (False, 23)
assert factories('r281-factories-restored.log') == (True, 25)
assert 'purged' in text('r281-purge-direct.log') and 'MainPID=832' in text('r281-cold-absent-check.log')
assert text('r281-policy-final.log').count('-j MASQUERADE') == 4
assert 'installed 3.0.0~git20261204232518.f5e7571-281' in text('r281-final-material.log')
assert text('r281-protected-after.log').splitlines()[0].startswith('55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead running 29706 ')
assert 'parked exited 0' in text('r281-park.log')
print('R281: kura-container f5e7571 installed on Core cc8b30d contributes the ContainerInstance factory; direct purge removes it; '
      'package-absent cold start keeps a legal Main without it; retained reinstall restores identical payload and the factory; '
      'no container engine was available, so no ContainerInstance activation is claimed')

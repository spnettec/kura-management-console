"""Cold-check R291: the UNMANAGED_CORE root cause, the Core pairing fix, and the refused mid-handback Core upgrade."""
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
assert text('core-lineage').strip().startswith('a04b2f5')
exits = dict(l.split('\t') for l in text('exit-codes.tsv').splitlines() if '\t' in l)
for name in ('clock-pairing-regression', 'dhcp-regression', 'bind-regression', 'build-support', 'core-reactor', 'core-deb'):
    assert exits[name] == '0', name
digest, name = text('core-sha256.txt').split(); assert digest.startswith('563cf2f1') and name.endswith('a04b2f5-1_arm64.deb')
assert 'git20261205025458.' in name
# The unchanged-helper traceback pinpoints the stale Networking drop-in digest.
trace = text('vm/r290-scene-trace-review3.log')
for needle in ('check_networking_dropin', 'Unexpected Networking drop-in for published credentials', 'kura_key_generation.py", line 114, in unit', "Failure: UNMANAGED_CORE"):
    assert needle in trace, needle
assert 'Installed key-service asset differs from its package manifest' in text('vm/r290-scene-debug-traceback.log')
pre = text('vm/pre-upgrade-state.log')
assert 'kura-core installed 6.0.0+api2~git20261205003854.265e788-1' in pre and 'dd9d53c293cc833747dd454188c47e9b0f10a4eca0eb8ebc23c0025a6532a2bf' in pre
up = text('vm/upgrade-core.log')
for needle in ('audit-clean-before', 'audit-clean-after', 'kura-core installed 6.0.0+api2~git20261205025458.a04b2f5-1',
               'post: kura 0,inactive firewall-boot active agent active writer active observer active'):
    assert needle in up, needle
drift = text('vm/startup-profile-drift.log')
assert 'CHANGED /opt/eclipse/kura/bin/kura_key_store.py' in drift and 'profileFiles 8 changed 2' in drift
refused = text('vm/trace-source-after-upgrade.log')
assert 'retired-handback-source-fd exit 1' in refused and 'CONFLICT: retained startup input changed during publication' in refused
final = text('vm/final-state.log')
for needle in ('kura-core installed 6.0.0+api2~git20261205025458.a04b2f5-1', 'audit-clean', '/var/lib/kura-management-nm-writer/nm-ownership/retirement.json', 'MainPID=0 Id=kura.service ActiveState=inactive'):
    assert needle in final, needle
vm = dict(l.split('\t') for l in text('vm/exit-codes.tsv').splitlines() if '\t' in l)
for name in ('pre-upgrade-state', 'upgrade-core', 'startup-profile-drift', 'park'):
    assert vm[name] == '0', name
print('R291: UNMANAGED_CORE was the stale Networking drop-in digest pinned by the Core key store and reboot broker; '
      'kura a04b2f5 accepts both reviewed templates; a Core upgrade during a pending handback is refused by the Agent (fence by design)')

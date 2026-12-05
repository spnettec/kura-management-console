"""Cold-check the R290 release chain: confirmed edit, stopped NAT source, retirement, inverse and the Core publication refusal."""
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
assert 'REBOUND' in text('r290b-boot3-owned-recovery.log') and 'refused=0 handover=0' in text('r290b-boot3-owned-recovery.log')
edit = text('r290b-confirmed-edit.log')
for needle in ("'state': 'COMMITTED'", '284893f1-3c86-4015-85d7-77ea39776a5e', 'confirmed address 203.0.113.3/24', 'Unicast reply from 203.0.113.3'):
    assert needle in edit, needle
assert 'same-boot' in text('r290b-original-main-stop-2.log')
nat = text('r290b-original-stop-nat-success.log')  # the successful first run; later reruns are refused by the approval bounds
for needle in ('boot-restore read-back 3 current 4', "'state': 'STOPPED_NAT_SOURCE_REVIEWED'", 'reject-changed-review exit 1', "'state': 'OBSERVED', 'kernelEffect': False", "'historical': True", "'state': 'STOPPED_SOURCE_VERIFIED'"):
    assert needle in nat, needle
assert "'state': 'OBSERVED', 'historical': True" in text('r290b-recover-original.log')
pub = text('r290b-original-publish.log')
for needle in ('kura-dhcp.service at publication 0', "'state': 'RETIRED'", "'state': 'RETIRED_INVERSE_REVIEWED'", "'state': 'RETIRED_INVERSE_APPLIED'",
               "'restoredOriginalRules': 120", "'state': 'RETIRED_HANDBACK_SOURCE_VERIFIED'", "'state': 'NM_HANDBACK_ABSENT'", 'publication-review exit 1', 'UNMANAGED_CORE'):
    assert needle in pub, needle
final = text('r290b-final-state.log')
for needle in ('boot ce28c2e6-4ede-4da5-8e3d-9726e92eb2ed', 'audit-clean', 'retire: RETIRED', 'retired-inverse-apply: RETIRED_INVERSE_APPLIED', 'retired-handback-source: RETIRED_HANDBACK_SOURCE_VERIFIED', '203.0.113.3/24', 'handover-refused=0 fw-fail=0'):
    assert needle in final, needle
assert 'MainPID=0' in final and 'ActiveState=inactive' in final
print('R290 release chain: after two legal owned boots the delegated edit commits, the stopped NAT source is reviewed/observed, the takeover is retired and '
      'inversed, the handback source is verified; the Core handback publication review then refuses UNMANAGED_CORE (not a pass, cause pending)')

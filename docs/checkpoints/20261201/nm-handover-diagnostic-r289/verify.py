"""Cold-check R289: native NM handover on an OrbStack (btrfs, LXC-detected) guest with the lock-evidence fix."""
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
assert text('r289-agent-revision-fixed').strip().startswith('017f799')
assert 'running 2 tests' in text('r289-arm64-build.log') and 'test result: ok. 2 passed' in text('r289-arm64-build.log')
pins = text('r289-vm-input-pins.tsv'); assert 'r289.017f799-1' in pins and '265e788' in pins and '9ef768b' in pins
inst = text('r289-vm-install.log') if (ev/'r289-vm-install.log').exists() else ''
companion = text('r289-vm-companion-install.log'); assert 'NoNewPrivileges=yes' in companion and 'zzzz-kura-dhcp-no-new-privileges.conf' in companion
exits = dict(l.split('\t') for l in text('r289-vm-exit-codes.tsv').splitlines() if '\t' in l)
assert 'history-compare identical' in text('r289-vm-exit-codes.tsv')
for name in ('companion-install', 'stock-resolver', 'upstream', 'configure-lan', 'device-types-settled', 'baseline-active', 'baseline-history', 'commission', 'review-detail', 'handover', 'approved-owner', 'approved-history', 'final-state', 'park'):
    assert exits.get(name) == '0', (name, exits.get(name))
assert 'put-before\t200' in text('r289-vm-configure-lan.log')
model = text('r289-vm-baseline-active.log')
assert '192.0.2.1:53' in model and '[2001:db8:235::1]:53' in model and '192.0.2.110,192.0.2.115' in model
commission = text('r289-vm-commission.log')
for needle in ('"rootProvisioned": true', 'nativeApply', "'state': 'FENCED'", 'nativeOriginal', 'initialize', 'initializationOriginal', 'Confirmed policy'):
    assert needle in commission, needle
handover = text('r289-vm-handover.log')
for needle in ("'state': 'STARTUP_VERIFIED'", "'state': 'COMMITTED'", 'Committed ownership and actual broker binding checked'):
    assert needle in handover, needle
owner = text('r289-vm-approved-owner.log')
for needle in ('Uid:\t999\t999\t999\t999', 'CapEff:\t0000000000000400', 'NoNewPrivs:\t1', 'lease /run/kura-key-service/writers/lease.lock', 'Recovery HTTPS 200'):
    assert needle in owner, needle
assert text('r289-vm-baseline-history.log') == text('r289-vm-approved-history.log')
final = text('r289-vm-final-state.log')
for needle in ('kura-management-agent installed 0.1.0~r289.017f799-1', 'audit-clean', 'writer 0:0:700', '/etc/kura/network-owner-agent', '/etc/kura/firewall-owner-agent',
               'refusals=0 dhcp-refused=1 fw-fail=0', 'MainPID=29491'):
    assert needle in final, needle
assert 'this descriptor does not hold the original exclusive system-change lock' in text('r289-r288vm-review-detail.log')
assert 'fs type=btrfs' in text('r289-r288vm-device-number-evidence.log') and '00:26:30126' in text('r289-r288vm-device-number-evidence.log')
assert text('r289-vm-protected-after.log').splitlines()[0].startswith('55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead running 29706 ')
print('R289: on an OrbStack btrfs guest the native NM handover review no longer refuses; the formal fence, native apply, '
      'initialization and STARTUP_VERIFIED -> COMMITTED handover complete, the new Main is the approved owner, and the LAN history is unchanged')

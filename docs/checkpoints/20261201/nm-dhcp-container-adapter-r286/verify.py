"""Cold-check R286: the DHCP daemon and worker keep NoNewPrivileges on an LXC-detected (OrbStack) guest."""
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
assert text('r286-core-lineage').strip().startswith('265e788')
text('r286-core-sha256.txt').split()[0] == 'af04415348ec5ec3422230d176ea696d7d357b215e54d085a936b381851b8227'
assert 'kura_6.0.0+api2~git20261205002915.662a399-1_arm64.deb' in text('r286-vm-input-pins.tsv')  # first install used the second build; the third build was upgraded in place
for name in ('clock-pairing-regression', 'dhcp-regression', 'bind-regression', 'build-support', 'core-reactor', 'core-deb'):
    assert dict(l.split('\t') for l in text('r286-exit-codes.tsv').splitlines())[name] == '0', name
install = text('r286-vm-install.log')
for line in ('kura-core installed 6.0.0+api2~git20261205002915.662a399-1', 'kura-management-agent installed 0.1.0~r235.d958345-1', '== install done =='):
    assert line in install, line
upgrade = text('r286-vm-core3-upgrade.log')
for line in ('audit-clean-before', 'audit-clean-after', 'kura-core installed 6.0.0+api2~git20261205003854.265e788-1', 'NoNewPrivileges=yes', 'https=302'):
    assert line in upgrade, line
final = text('r286-vm-final-state.log')
for needle in ('kura-core installed 6.0.0+api2~git20261205003854.265e788-1', 'audit-clean',
               'NoNewPrivileges=yes', '/usr/lib/systemd/system/kura-dhcp.service.d/zzzz-kura-dhcp-no-new-privileges.conf',
               '/run/systemd/system/service.d/zzz-lxc-service.conf', 'kura-dhcp pid=23336 nnp=1', 'refused=0 unpaired=0',
               '{"error": "CONFLICT"}', '0:0:700'):
    assert needle in final, needle
assert 'put-before\t200' in text('r286-vm-configure-lan.log') and 'Result=success' in text('r286-vm-lan-fixture.log')
assert text('r286-vm-park.log').strip() == ''
assert text('r286-vm-protected-after.log').splitlines()[0].startswith('55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead running 29706 ')
print('R286: Core 265e788 keeps NoNewPrivileges=yes effective for kura-dhcp.service and kura-dhcp-service@.service under the OrbStack lxc drop-in; '
      'the paired DHCP actor no longer refuses applies (0 refusals) and the daemon runs with NoNewPrivs=1; the NM writer handover review still returns CONFLICT (not a pass)')

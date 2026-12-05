"""Cold-check R292: takeover -> owned boot -> handback publication -> released boot -> ordinary Main -> re-takeover on an OrbStack guest."""
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
exits = dict(l.split('\t') for l in text('exit-codes.tsv').splitlines() if '\t' in l)
for name in ('create', 'deps', 'stage', 'companion-install', 'lan-fixture', 'configure-lan', 'baseline-active', 'baseline-history', 'commission', 'handover', 'approved-owner',
             'unprepared-boot', 'stop', 'start', 'boot-owned-id', 'relink', 'cold-observe', 'confirmed-edit', 'original-main-stop', 'original-candidate', 'original-main-stop-2',
             'original-stop-nat', 'original-publish', 'release-plan', 'release-apply', 'release-stop', 'release-start', 'release-gate', 'relink-release', 'ordinary-after-release',
             'retakeover-prepare', 'retakeover-archive', 'retakeover-fresh-plan', 'retakeover-fence', 'retakeover-startup', 'retakeover-final', 'final-state', 'park',
             'boot5-start', 'boot5-observe', 'boot5-relink', 'expiry', 'boot6-start', 'boot6-observe', 'boot6-relink', 'final-state-boot6'):
    assert exits[name] == '0', name
assert exits['install'] == '1' and exits['prepare-cold'] == '1'  # documented script tails; the product steps succeeded
assert 'git20261205025458.a04b2f5-1' in text('control/input-pins.tsv')
install = text('install-first-record-observer-version-unbound.log')
assert 'PACKAGE-PAIR core=563cf2f18912957faceb17f72f34d0ea7d94d70c1d3dd563ab3eb4c80598afaa' in install and '== install done ==' in install
handover = text('handover.log')
for needle in ("'state': 'OLD_JVM_ASSOCIATED'", "'state': 'FILES_PUBLISHED'", "'state': 'STARTUP_VERIFIED'", "Startup activate {'state': 'COMMITTED', 'operationId': 'd589fb77-fb82-4be3-8ff8-06f9688eed60'}"):
    assert needle in handover, needle
owner = text('approved-owner.log')
for needle in ('Root 1048750:257', 'MainPID=24753', 'Java Main 24753 lease /run/kura-key-service/writers/lease.lock', 'NoNewPrivs:\t1', 'Recovery HTTPS 200'):
    assert needle in owner, needle
unprepared = text('unprepared-boot.log'); assert 'unprepared boot e4ac68a0' in unprepared and 'MainPID=0 Id=kura.service ActiveState=inactive' in unprepared
assert 'enabled enabled enabled enabled' in text('prepare-cold.log')
cold = text('cold-observe.log')
for needle in ('now ce6ac663-e012-4823-8d36-27b58ec9e4f4', 'same-root', '"state":"REBOUND"', 'refused=0 handover-refused=0', 'Id=kura.service ActiveState=active SubState=running'):
    assert needle in cold, needle
relink = text('relink.log'); assert relink.count(':activated') == 4 and 'masked' in relink
edit = text('confirmed-edit.log')
for needle in ("'state': 'COMMITTED'", '9273b71d-57a8-4fc7-92e7-f72ad9471c1e', 'confirmed address 203.0.113.3/24', 'Unicast reply from 203.0.113.3'):
    assert needle in edit, needle
candidate = text('original-candidate.log'); assert 'rec-dcdd06db-c674-4781-87e0-97eea139b531' in candidate and 'Installed projection verified one archived address change' in candidate
assert 'https=000' in text('kura-restart-nat.log') and 'imported current native source changed' in text('same-boot-restart-refusal.log')
nat = text('original-stop-nat.log')
for needle in ('boot-restore read-back 3 current 4', "'state': 'STOPPED_NAT_SOURCE_REVIEWED'", 'reject-changed-review exit 1', "'state': 'OBSERVED', 'kernelEffect': False, 'dispatchEnabled': False, 'ownerGrant': False, 'historical': True",
               "'state': 'STOPPED_SOURCE_VERIFIED'", 'Native generation unchanged by metadata settlement 4'):
    assert needle in nat, needle
pub = text('original-publish.log')
for needle in ("'state': 'RETIRED'", "'state': 'RETIRED_INVERSE_REVIEWED'", "'state': 'RETIRED_INVERSE_APPLIED'", "'state': 'RETIRED_HANDBACK_SOURCE_VERIFIED'", "'state': 'NM_HANDBACK_ABSENT'",
               "'changes': ['net.interface.y289edit.config.ip4.address']", "'state': 'NM_HANDBACK_PUBLISHED'", "'snapshotId': '1796440393819'",
               'Published snapshot_1796440393819.xml d151750c3cacc240ac97db251e2f234ea97b6a71fbf7089b0a3f84fd1a9070b5'):
    assert needle in pub, needle
assert 'UNMANAGED_CORE' not in pub
plan = text('release-plan.log')
for needle in ('original handback release review changed', 'Review digest 7afce5f844a7eb2104f0460e3e78a8f51da1be2a532c6ebf81c4cb2cb16523f9', 'ownerGrant=false; kernel and fences unchanged'):
    assert needle in plan, needle
apply = text('release-apply.log')
for needle in ('original handback release approval digest differs', 'Exact outside-table declarations, ordered rule handles and parameters preserved 228', 'same-id-no-redispatch exit 0',
               'Released original d589fb77-fb82-4be3-8ff8-06f9688eed60 9273b71d-57a8-4fc7-92e7-f72ad9471c1e rec-dcdd06db-c674-4781-87e0-97eea139b531'):
    assert needle in apply, needle
assert apply.rstrip().endswith(' 6')
gate = text('release-gate.log'); assert '{"bootId":"899e53e6-42c4-44b9-825a-bdf3e3e3efc6","state":"HANDBACK_RELEASED"}' in gate and 'refused=0' in gate
ordinary = text('ordinary-after-release.log')
for needle in ('kura Main before the ordinary check: 1233', '203.0.113.3/24', 'Error: No such file or directory', 'oifname "y289wan" masquerade', 'Ordinary Main 1233 HTTPS 302', 'java",pid=1233,fd=146',
               '2026-12-05T11:14:51,497 [] INFO  o.e.k.n.NMDbusConnector - Applying configuration using NetworkManager Dbus connector'):
    assert needle in ordinary, needle
archive = text('retakeover-archive.log')
assert 'exact original release digest required' in archive and 'Archived original writer paths 57' in archive and '"state": "NM_OWNER_ARCHIVED"' in archive
fresh = text('retakeover-fresh-plan.log')
for needle in ("Archived operation reuse refused before export {'error': 'CONFLICT'}", 'New original PREPARED and read back e4817249-bab8-40b4-baa7-885b996069c3', 'Old owner archived and read back alongside new plan'):
    assert needle in fresh, needle
assert 'Live nft rules before/after and original replacement comments: (163, 0) (163, 120)' in text('retakeover-fence.log')
startup = text('retakeover-startup.log')
for needle in ('New Kura Main exposes actual ownership 1233 -> 9864', "Startup activate {'state': 'COMMITTED', 'operationId': 'e4817249-bab8-40b4-baa7-885b996069c3'}", 'Committed ownership and actual broker binding checked'):
    assert needle in startup, needle
final = text('retakeover-final.log')
for needle in ('New current operation e4817249-bab8-40b4-baa7-885b996069c3 COMMITTED', 'New ownership verified with the actual registered Core cohort', 'Old archived lease SHA-256 54605facbccfd4e0432d54914af357d783a9b9c7a31505860c49c6ebef88adec',
               'New active lease SHA-256 9c282d255ea6472e2d1e3ced218bc621005699420e480b5caf084e7be3d1fd3e'):
    assert needle in final, needle
assert final.count(' OK') >= 57 and 'Traceback' not in final
state4 = text('final-state-boot4.log')
for needle in ('899e53e6-42c4-44b9-825a-bdf3e3e3efc6', 'Main 9864 uid 999 nnp 1 lease /run/kura-key-service/writers/lease.lock', 'refused=0 handover-refused=1 dhcp-refused=0'):
    assert needle in state4, needle
boot5 = text('boot5-observe.log')
for needle in ('now abb47b11-9196-4ae5-8f6d-9b9d101ee93a', 'new-boot', 'same-root', '"state":"REBOUND"', 'refused=0 handover-refused=0', 'Id=kura.service ActiveState=active SubState=running'):
    assert needle in boot5, needle
expiry = text('expiry.log')
for needle in ("Authoritative NAT pair y289lan4 y289wan", "prepare {'state': 'PREPARED'", "apply {'state': 'WAIT_CONFIRM'", 'Own checkpoint ao 1', 'Unicast reply from 203.0.113.4',
               'Wrong original transaction rejected, same checkpoint retained', 'NetworkManager released checkpoint before any recovery call, wait=', 'Unicast reply from 203.0.113.3',
               "recover {'state': 'ROLLED_BACK', 'action': 'expired-rollback'}", 'archive {}', 'Expired original transaction settled and archived; confirmed address and profile retained 0089d0a6-4abf-4840-9e3e-9e49d953a469'):
    assert needle in expiry, needle
assert "FORBIDDEN" in text('expiry-first-attempt-no-nat-matrix.log')
assert '"archived": "a27cff8a-cb4e-4fcf-b6cd-b6e740d26256"' in text('orphan-prepared-archive.log')
state = text('final-state.log')
for needle in ('abb47b11-9196-4ae5-8f6d-9b9d101ee93a', 'kura-core installed 6.0.0+api2~git20261205025458.a04b2f5-1', 'kura-networking installed 3.0.0~git20261204214306.9ef768b-275',
               'kura-management-agent installed 0.1.0~r289.017f799-1', 'audit-clean', 'Root 1048750:257', 'Writer Root 1048750:30756', 'Main 1070 uid 999 nnp 1 lease /run/kura-key-service/writers/lease.lock',
               'refused=0 handover-refused=0 dhcp-refused=0', '203.0.113.3/24', 'https=302', '/var/lib/kura-management-nm-writer/nm-owner-history/d589fb77-fb82-4be3-8ff8-06f9688eed60/complete.json',
               'd151750c3cacc240ac97db251e2f234ea97b6a71fbf7089b0a3f84fd1a9070b5  /opt/eclipse/kura/user/snapshots/snapshot_1796440393819.xml'):
    assert needle in state, needle
assert 'rules 163 marked 120' in text('retakeover-policy.log')
protected = text('protected-after.log'); assert '01M8RG4NQQ4MX3X2VCGE9BRFWF running yofc-publication-r21-20261201' in protected and 'park rc=0' in protected
assert text('vm-raw/release/boot-proof.json').strip() == '{"bootId":"899e53e6-42c4-44b9-825a-bdf3e3e3efc6","state":"HANDBACK_RELEASED"}'
assert int(text('space-after-cleanup.tsv').split()[1]) > int(text('space-after.tsv').split()[1])
boot6 = text('boot6-observe.log')
assert 'now d1ae92e4-c9e9-4110-b752-1052d81a214a' in boot6 and '"state":"REBOUND"' in boot6 and 'refused=0 handover-refused=0' in boot6
packets = text('owned-packets.log')
for needle in ('Id=kura-dhcp.service ActiveState=inactive', '192.0.2.1:53 [2001:db8:235::1]:53', 'udhcpc: no lease, failing', 'dhcp-probe rc=1 leases=0', 'Network is unreachable'):
    assert needle in packets, needle
assert "AssertionError: ('0x8182', 1, 0)" in text('owned-packets-static.log')  # SERVFAIL from the distro-default named
assert 'named.conf.options' in text('owned-services-state.log') and '-rw-r--r-- 1 root bind 43 ' in text('owned-services-state.log')
assert 'MainPID=1816' not in text('final-state-boot6.log') and 'Id=kura-dhcp.service ActiveState=inactive' in text('final-state-boot6.log')
print('R292 (continued): the re-taken-over gateway crossed another real boot and settled a naturally expired checkpoint via expired-rollback; R292: on an OrbStack guest with Core a04b2f5 the owned gateway crossed a real boot, published the handback, released, '
      'recovered an ordinary legal Main after a real reboot, and was re-taken over under a new operation with the old owner archived')

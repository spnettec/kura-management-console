#!/usr/bin/env python3
"""R335: R306/R316 CONFLICT attributed to Kura's ETHERNET role on a veth link (NM DeviceType 20) which the Agent
only accepted as DeviceType 1; fixed in Agent 23508ca and re-run live with the ordinary Ethernet LAN through the
whole trusted takeover chain."""
import os, hashlib, subprocess
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
# E1: the ordinary profile argument is not the cause
for n in ('e1-review-without-profile.log', 'e1-review-with-profile.log'):
    assert '-> {"result"' in text(n) and 'CONFLICT' not in text(n), n
assert 'kura restarted with ordinary profile: gwt https 302' in text('e1-ordinary-profile.log')
# E2: the in-place upgrade history is not the cause
for needle in ('networking upgrade rc=0', 'CONFIGURED install', 'core upgrade rc=0', 'CONFIGURED upgrade', 'direct agent upgrade rc=1 (fence expected)'):
    assert needle in text('e2-upgrade.log'), needle
u = text('e2-upgrade-agent.log')
for needle in ('Maintenance APPLIED', 'audit=0', 'gwt https 302'):
    assert needle in u, needle
assert '-> {"result"' in text('e2-review.log') and 'CONFLICT' not in text('e2-review.log')
# E3: an ordinary (veth) Ethernet interface is the cause, on a fresh and on an upgraded guest
for n in ('e2-eth-gw9-add.log', 'e2-eth-gw10-add.log'):
    assert '"error": "CONFLICT"' in text(n), n
j = text('e2-eth-gw9-journal.log')
assert j.count('CONFLICT: managed CM role differs from the actual adopted backend device') >= 4
assert 'CONFLICT: native writer broker review (CONFLICT: managed CM role differs from the actual adopted backend device)' in j
d = text('e2-eth-gw10-add.log')
assert 'y336eth agentDeviceType 20 managed True profile 802-3-ethernet | NM DeviceType 20 Managed true' in d
assert text('e2-eth-gw9-teardown.log').count('UNSUPPORTED: managed CM role endpoint has no adopted backend mapping') >= 2
# fix
patch = text('agent-commit-23508ca.patch')
for needle in ('"ETHERNET"=>&[1,20]', 'expected.contains(&device.device_type)', 'matches!(device_type, 1 | 20)',
               'fn an_ethernet_role_adopts_a_physical_or_virtual_ethernet_backend_and_no_other',
               'fn a_virtual_ethernet_link_reports_the_same_supported_wired_shape'):
    assert needle in patch, needle
t = text('e3-linux-tests-full.log')
assert '860 passed; 0 failed; 54 ignored' in t and 'FAILED' not in t and t.count('test result:') == 2
sha = [l.split()[0] for l in text('deb-sha256.txt').splitlines() if l.strip()]
assert len(sha) == 2 and all(len(k) == 64 for k in sha)
assert '8018aa2e215f9f3efdbacdb06e9f155fb18959d6e3cd7f8406d921a392cbf3e3' in text('e3-arm64-build.log')
assert '1c54591657dda3fd270c9108b3e7a1b7f0d36295e848dcd2f765efcf66ee2789' in text('e3-arm64-build.log')
# live re-run
up = text('e3-upgrade-agent.log')
for needle in ('0.1.0~r335.23508ca-1', 'Maintenance APPLIED', 'audit=0', 'gwt https 302'):
    assert needle in up, needle
r = text('e3-review-fixed.log')
assert '-> {"result"' in r and 'y335eth agentDeviceType 20 managed True profile 802-3-ethernet | NM DeviceType 20 Managed true' in r and 'refused' not in r
c = text('e3-commission.log')
for needle in ("'state': 'PREPARED'", "'state': 'FENCED'", "'state': 'APPLIED'", "'state': 'COMMITTED'", '(175, 132)', 'd29e10f3-7f21-487b-8244-a362b0f62bfb'):
    assert needle in c, needle
h = text('e3-handover.log')
for state in ('PREPARED', 'OLD_JVM_ASSOCIATED', 'FILES_PUBLISHED', 'STARTED', 'STARTUP_VERIFIED', 'COMMITTED'):
    assert f"'state': '{state}'" in h, state
assert 'Committed ownership and actual broker binding checked' in h
a = text('e3-approved-owner.log')
assert a.count(':activated') == 6 and 'kura-y335eth-connection:y335eth:activated' in a and 'Recovery HTTPS 200' in a
un = text('e3-unprepared-observe.log'); assert 'refused=1' in un and 'REBOUND' not in un
pc = text('e3-prepare-cold.log'); assert 'enabled enabled enabled enabled' in pc and 'idempotent' in pc
cold = text('e3-cold-observe.log')
for needle in ('new-boot', 'same-root', '"state":"REBOUND"', 'refused=0 handover-refused=0', 'kura-y335eth-connection:y335eth:activated', '644 root:root /etc/sysctl.d/90-yofc-nm-owned-forwarding.conf'):
    assert needle in cold, needle
e = text('e3-edit-eth.log')
for needle in ("'wiredShape': True", "{'lan': 'y289lan4', 'wan': 'y289wan2'}", "'state': 'PREPARED'", "'state': 'WAIT_CONFIRM'",
               "'state': 'COMMITTED'", "confirmed ('10.235.0.3/24', '10.235.0.3/24', '1400') matrix 7a7995eb-aa32-47ba-997d-2106ccc355c8"):
    assert needle in e, needle
assert "get('ownership') == 'CURRENT_CORE_VERIFIED'" in text('e3-stale-edit-eth-settle-window.log') and 'AssertionError' in text('e3-stale-edit-eth-settle-window.log')
assert '"state":"REBOUND"' in text('e3-unrelinked-restart-boot.log')
assert 'Id=kura-dhcp.service ActiveState=active' in text('e3-owned-services-state.log') and 'Id=named.service ActiveState=active' in text('e3-owned-services-state.log')
f = text('e3-final-state.log')
for needle in ('refused=0 handover-refused=0 dhcp-refused=0', 'audit-clean', 'installed 0.1.0~r335.23508ca-1'):
    assert needle in f, needle
assert f.count(' installed ') == 4
v = text('e3-vm-inventory-before-delete.log')
assert 'yofc-publication-r21-20261201' in v and v.split('after:')[1].count('yofc-') == 1
# the side finding is recorded with its own artefacts
assert 'Malformed network value for net.interface.y289wan2.config.ip6.prefix' in text('e2-write-after.json')
rows = [l.split('\t') for l in text('e3-exit-codes.tsv').splitlines() if l.strip()]
allowed = {'review-fixed', 'unprepared-observe'}
assert all(rc == '0' or label in allowed for label, rc in rows), rows
print('R335: ordinary profile and upgrade history excluded; veth-as-ETHERNET CONFLICT reproduced with its cause on two guests; '
      'Agent 23508ca (860/0) adopts DeviceType 1|20; live: review -> commission -> handover -> owned cold boot REBOUND -> typed edit on the Ethernet LAN COMMITTED; 5/12')

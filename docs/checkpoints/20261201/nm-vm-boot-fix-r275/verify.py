"""Cold-check the R275 fix attempt: launcher verified by hand, paired packages built, VM verification blocked by ownership."""
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
manual = text('r274-launcher-manual-run.log')
assert '-P INPUT DROP' in manual and 'launcher rc=0' in manual
assert 'Deactivated successfully' in text('r274-publish-instances-after-launcher.log') and 'status=1' not in text('r274-publish-instances-after-launcher.log')
assert 'kura-firewall-publish@16-' in text('r274-publish-instances-after-launcher.log')
exits = dict(l.split('\t') for l in text('r275-exit-codes.tsv').splitlines())
assert exits == {'build-networking': '0', 'agent-source': '0', 'arm64-package': '0'}, exits
assert text('r275-networking-lineage').startswith('9ef768b4d990c2bbe03a923698b8df5496689fc3 Start the legacy firewall launcher before every Kura start')
assert text('r275-agent-revision').startswith('9f54d9e8989df56db61680029f6d8a77c38f6486')
assert 'unchanged compiled source inputs' in text('r275-agent-binary-lineage.txt')
assert 'TOTAL\t2292\t0\t0\t0' in text('r275-formal-tests-summary.tsv')
install = text('r275-r275b-install.log'); assert 'kura-networking installed 3.0.0~git20261204214306.9ef768b-275' in install and 'kura-management-agent installed 0.1.0~r275.9f54d9e-1' in install and '== install done ==' in install
assert 'Result=success' in text('r275-r275b-fixture-resume.log')
diag = text('r275-r275b-ownership-refusal.log'); assert 'NM_OWNERSHIP_UNREADABLE' in diag
final = text('r275-r275b-final-state.log'); assert final.startswith('active 0')  # Kura active, no NAT rule; refusals are in the refusal log
assert text('r275-only-running-test-vm').split()[0] == 'yofc-publication-r21-20261201'
print('R275: launcher restores the recorded baseline by hand (R274 VM) and publications then succeed; paired Networking 9ef768b + '
      'agent 9f54d9e packages built and install cleanly; VM verification NOT passed - with the launcher ordered at boot the agent '
      'ownership reader answers NM_OWNERSHIP_UNREADABLE and the NM provider refuses every update; fix incomplete')

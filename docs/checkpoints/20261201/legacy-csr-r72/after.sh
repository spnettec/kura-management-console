#!/bin/sh
set -eu
cd /var/tmp/r72
test "$(hostname)" = yofc-legacy-csr-r72-20261202
test "$(cat boot)" != "$(cat /proc/sys/kernel/random/boot_id)"
test "$(cat original-root)" = "$(stat -c '%d:%i' /)"
test "$(dpkg-query -W -f='${db:Status-Status}' kura-management-agent)" = unpacked
test "$(systemctl show -p MainPID --value kura-management-agent)" = 0
sha256sum --quiet -c original.sha256
sha256sum --quiet -c fixture.sha256
dpkg --configure kura-management-agent
test "$(dpkg-query -W -f='${db:Status-Status}' kura-management-agent)" = installed
test "$(systemctl show -p MainPID --value kura-management-agent)" = 0
test -z "$(dpkg --audit)"
cmp new/packaging/setup.py /usr/lib/kura-management-agent/setup.py
python3 -B - <<'PY'
import sys, hashlib
from pathlib import Path
sys.path.insert(0,'/usr/lib/kura-management-agent')
from setup import Setup, STATE, CONFIG
root=Path('/var/tmp/r72/offline-fixture')
s=Setup(root)
base=s.path(STATE+'/certificate-requests')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def snapshot():return {p.name:digest(p) for p in base.iterdir()}
original=snapshot()
try:
    s.activate_pending_certificate('https://r72.invalid:8444',Path('issuer.pem'),Path('issuer.pem'))
except RuntimeError as error:
    assert 'does not match the locally generated key' in str(error)
else:
    raise AssertionError('mismatch accepted')
assert snapshot()==original and not s.path(CONFIG+'/agent.env').exists()
print('wrong public key refused; all three original fixture files unchanged')
s.activate_pending_certificate('https://r72.invalid:8444',Path('issuer.pem'),Path('signed.pem'))
assert digest(s.path(CONFIG+'/agent.key'))==original['agent.key']
assert digest(s.path(CONFIG+'/agent.pem'))==digest(Path('signed.pem'))
assert s.settings()['AGENT_GATEWAY_ID']=='r72-offline-fixture'
assert not base.exists()
print('original CSR key and signed certificate paired; fixture generation='+s.settings()['AGENT_BINDING_GENERATION'])
PY
sha256sum --quiet -c original.sha256
kura-agent-setup activate
systemctl is-active kura-management-agent NetworkManager
grep -qx 'AGENT_REMOTE_ENABLED=0' /etc/kura-management-agent/agent.env
test ! -e /etc/kura-management-agent/agent.key
sha256sum --quiet -c original.sha256
cat /proc/sys/kernel/random/boot_id
dpkg-query -W kura-management-agent

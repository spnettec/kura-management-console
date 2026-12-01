#!/bin/sh
set -eu
r=.management-restart-20261201/legacy-import-r75
b=.management-restart-20261201/release-r37
test "$(hostname)" = yofc-import-r75-20261202
python3 "$r/source/packaging/build.py" deb --binary "$b/agent-target/release/yofc-management-agent" --sha256 86308aec6b414b2c9dd7c6a845985e24f3c8bfba17deb018047c9ad90d764f37 --architecture arm64 --version 0.1.0~r75.1.ec8136c-1 --destination /var/tmp/r75-build --source-manifest "$r/source/source-manifest.json" --bridge-bundle "$b/artifacts/agent-native-r37/root/usr/share/kura-management-agent/java/org.eclipse.kura.management.bridge.jar" --bridge-sha256 daaa8964ea2b77fe3c88d2291c0ca7c37631add743780828ea15cc8b633de867 --core-loader-sha256 547a54ef690cb38f4895bfd659883c32a0003addb53bd633a236daffc706b033 --runtime-profile legacy-root-v1 > /var/tmp/r75-manifest.json
old=.management-restart-20261201/legacy-return-r74/artifacts/agent.deb
new=$(ls /var/tmp/r75-build/*.deb)
dpkg --compare-versions "$(dpkg-deb -f "$new" Version)" gt "$(dpkg-deb -f "$old" Version)"
dpkg -i "$old"
systemctl is-active kura-management-agent
systemctl stop kura-management-agent
state=/var/lib/kura-management-agent
pending=$state/certificate-requests
test ! -e "$pending"
install -d -m 700 "$pending"
# Represent an interruption after directory creation, before any key exists.
stat -c '%d:%i %a %u:%g' "$pending" > /var/tmp/r75-slot
test ! -e "$state/remote-management.json"
sha256sum /etc/kura-management-agent/agent.env > /var/tmp/r75-before
dpkg -i "$new"
test "$(systemctl show -p MainPID --value kura-management-agent)" = 0
if /usr/sbin/kura-agent-setup import-identity --endpoint https://localhost:22575 --gateway r75-legacy --ca /missing/ca --cert /missing/cert --key /missing/key >/var/tmp/r75-refusal 2>&1; then exit 1; else echo "import rc=$?"; fi
grep 'pending certificate request' /var/tmp/r75-refusal
# Public fixture only. Bundle parsing must finish; pending ownership wins before key validation.
python3 - <<'PYBUNDLE'
from pathlib import Path
import hashlib, io, json, ssl, tarfile
public=Path('kura-management-console/docs/checkpoints/20261201/legacy-return-r74')
parts={'ca.pem':(public/'issuer.pem').read_bytes(),'agent.pem':(public/'signed.pem').read_bytes(),'agent.key':b'public fixture placeholder'}
def der_hash(name):
    return hashlib.sha256(ssl.PEM_cert_to_DER_cert(parts[name].decode())).hexdigest()
parts['manifest.json']=json.dumps(dict(schemaVersion=1,purpose='identity',gatewayId='r75-legacy',endpoint='https://localhost:22575',caFingerprint=der_hash('ca.pem'),certificateFingerprint=der_hash('agent.pem'))).encode()
with tarfile.open('/var/tmp/r75-public.tar','w',format=tarfile.USTAR_FORMAT) as out:
    for name,data in parts.items():
        item=tarfile.TarInfo(name)
        item.size=len(data)
        out.addfile(item,io.BytesIO(data))
PYBUNDLE
chmod 600 /var/tmp/r75-public.tar
if /usr/sbin/kura-agent-setup import-bundle /var/tmp/r75-public.tar >/var/tmp/r75-bundle-refusal 2>&1; then exit 1; else echo "bundle rc=$?"; fi
grep 'pending certificate request' /var/tmp/r75-bundle-refusal
stat -c '%d:%i %a %u:%g' "$pending" | cmp /var/tmp/r75-slot -
test -z "$(ls -A "$pending")"
test ! -e "$state/remote-management.json"
sha256sum -c /var/tmp/r75-before
test ! -e /etc/kura-management-agent/agent.pem
test -z "$(dpkg --audit)"
sha256sum "$old" "$new"
cmp "$r/source/packaging/setup.py" /usr/lib/kura-management-agent/setup.py

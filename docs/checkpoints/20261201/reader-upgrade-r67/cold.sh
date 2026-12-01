#!/bin/sh
set -eu
umask 077
cd /var/tmp/r67
root=$1
machine=$2
phase=$3
boot=$4
test "$(stat -c '%d:%i' /)" = "$root"
test "$(sha256sum /etc/machine-id | cut -d ' ' -f1)" = "$machine"
candidate_version=$(dpkg-deb -f ./candidate.deb Version)
case "$phase" in
  unpack)
    test "$(cat /proc/sys/kernel/random/boot_id)" = "$boot"
    test ! -e /var/lib/kura-key-service/maintenance.json
    test ! -e unpack-dispatch
    test -z "$(dpkg --audit)"
    old_version=$(dpkg-query -W -f='${Version}' kura-core)
    test "$old_version" = '6.0.0+api2~git20261201215324.7d87406-1'
    dpkg --compare-versions "$candidate_version" gt "$old_version"
    printf '%s\n' "older=$old_version" "newer=$candidate_version"
    printf '%s  %s\n' "$5" candidate.deb | sha256sum --strict -c -
    work=/opt/eclipse/kura/data/r67-settled
    test -f "$work/seed.passed"
    systemctl show -p ActiveState -p MainPID kura.service
    systemctl disable --now kura.service
    test "$(systemctl show -p MainPID --value kura.service)" = 0
    snapshot="/opt/eclipse/kura/user/snapshots/snapshot_$(cat "$work/snapshot-id").xml"
    test -s "$snapshot"
    sha256sum /etc/kura/credentials/kura_encryption_key /etc/kura/credentials/provisioned.json \
        "$snapshot" "$work/snapshot-id" "$work/snapshot-pid-digest" "$work/seed.receipt" \
        /opt/eclipse/kura/plugins/3s/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar > continuity.sha256
    find /var/lib/kura-key-service/package-history -maxdepth 1 -name '*.json' -type f -printf '%f\n' > predecessor-history.txt
    test "$(wc -l < predecessor-history.txt)" = 1
    date --iso-8601=seconds > unpack-dispatch
    dpkg --unpack ./candidate.deb
    test "$(dpkg-query -W -f='${db:Status-Status} ${Version}' kura-core)" = "unpacked $candidate_version"
    test "$(systemctl show -p MainPID --value kura.service)" = 0
    python3 - <<'PY' > maintenance-id.txt
from pathlib import Path
import json, uuid
operation=json.loads(Path('/var/lib/kura-key-service/maintenance.json').read_text())
assert operation['firstAction']=='upgrade' and operation['state']=='MAINTENANCE'
assert str(uuid.UUID(operation['id']))==operation['id']
print(operation['id'])
PY
    printf 'original-maintenance=%s\n' "$(cat maintenance-id.txt)"
    sha256sum /var/lib/kura-key-service/maintenance.json /opt/eclipse/.kura-preserve/.capture.json \
      /opt/eclipse/.kura-preserve/.payload-issued.json > fence.sha256
    stat -c '%d:%i' /opt/eclipse/.kura-preserve > preserve-identity.txt
    dpkg-query -W -f '${db:Status-Abbrev} ${Version}\n' kura-core
    ;;
  configure)
    manifest_hash=$5
    config_hash=$6
    test "$(cat /proc/sys/kernel/random/boot_id)" != "$boot"
    test -e unpack-dispatch
    test ! -e configure-dispatch
    test "$(systemctl show -p MainPID --value kura.service)" = 0
    test "$(dpkg-query -W -f='${db:Status-Status} ${Version}' kura-core)" = "unpacked $candidate_version"
    test "$(stat -c '%d:%i' /opt/eclipse/.kura-preserve)" = "$(cat preserve-identity.txt)"
    sha256sum --strict -c fence.sha256
    printf 'root=%s\n' "$root"
    printf 'boot='; cat /proc/sys/kernel/random/boot_id
    date --iso-8601=seconds > configure-dispatch
    dpkg --configure kura-core
    test "$(dpkg-query -W -f='${db:Status-Status} ${Version}' kura-core)" = "installed $candidate_version"
    test -z "$(dpkg --audit)"
    test ! -e /var/lib/kura-key-service/maintenance.json
    test "$(systemctl show -p MainPID --value kura.service)" = 0
    sha256sum --strict -c continuity.sha256
    for path in plugins/4s libexec/key-recovery/lib; do
        printf '%s  %s\n' "$config_hash" "/opt/eclipse/kura/$path/org.eclipse.kura.core.configuration-3.0.0-SNAPSHOT.jar" | sha256sum --strict -c -
    done
    printf '%s  %s\n' "$manifest_hash" /opt/eclipse/kura/libexec/key-backup/manifest.json | sha256sum --strict -c -
    python3 - "$candidate_version" "$manifest_hash" <<'PY'
import hashlib, hmac, json
from pathlib import Path
import sys
expected_version, expected_manifest=sys.argv[1:]
stage=Path('/var/tmp/r67')
original=(stage/'maintenance-id.txt').read_text().strip()
predecessor=(stage/'predecessor-history.txt').read_text().strip().removesuffix('.json')
state=Path('/var/lib/kura-key-service')
op=json.loads((state/'package-history'/f'{original}.json').read_text())
assert op['maintenanceId']==original and op['previousMaintenanceId']==predecessor
assert op['manifestSha256']==expected_manifest and op['firstAction']=='upgrade'
key=(state/'journal.key').read_bytes()
assert len(key)==32
receipts=Path('/var/lib/kura-package-configure')/original
bodies={}
for phase in ('ready','configured'):
    body=json.loads((receipts/f'{phase}.json').read_bytes())
    tag=body.pop('tag')
    assert body['maintenanceId']==original and body['phase']==phase
    assert body['packageVersion']==expected_version and body['manifestSha256']==expected_manifest
    data=json.dumps(body,sort_keys=True,separators=(',',':')).encode('ascii')
    assert hmac.compare_digest(tag,hmac.new(key,b'kura-core-postinst-v1\0'+data,hashlib.sha256).hexdigest())
    assert body['recovery']['mode']=='upgrade'
    bodies[phase]=body['recovery']
    print(f'{phase.upper()} HMAC verified, operation={original}, predecessor={predecessor}')
assert bodies['ready']==bodies['configured']
PY
    dpkg-query -W -f '${db:Status-Abbrev} ${Version}\n' kura-core
    ;;
  *) exit 2 ;;
esac

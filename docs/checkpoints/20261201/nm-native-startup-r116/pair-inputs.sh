#!/bin/bash
set -euo pipefail
umask 077
root="$PWD/.management-restart-20261201"
r="$root/nm-native-startup-r116"
prior="$root/reader-upgrade-r67/artifacts"
frozen="$root/nm-native-startup-r115/inputs"
packager=sha256:18ffb323c2f32d8aa17cdc07bf06be60ca3c307e44f1ed794861d5247fe24618
docker --context orbstack run --rm -i --network none --memory 550m --cpus 1 --platform linux/arm64 \
  --label com.yofc.acceptance.run=r116-pair --mount "type=bind,src=$r,dst=/work" \
  --mount "type=bind,src=$prior,dst=/previous,readonly" \
  --mount "type=bind,src=$frozen,dst=/r115,readonly" \
  --entrypoint /bin/bash "$packager" -se <<'VERIFY'
set -euo pipefail
cd /work
core=artifacts/kura-core.deb
net=artifacts/kura-networking.deb
test "$(dpkg-deb -f "$core" Architecture)" = arm64
test "$(dpkg-deb -f "$net" Architecture)" = all
prior=(/previous/kura_*_arm64.deb)
test "${#prior[@]}" = 1
dpkg --compare-versions "$(dpkg-deb -f "${prior[0]}" Version)" lt "$(dpkg-deb -f "$core" Version)"
dpkg --compare-versions "$(dpkg-deb -f /r115/kura-networking.deb Version)" lt "$(dpkg-deb -f "$net" Version)"
dpkg-deb -f "$core" Package Version Architecture Depends
dpkg-deb -f "$net" Package Version Architecture Depends
sha256sum --strict -c <(sed 's|  |  artifacts/|' evidence/core-networking.sha256)
vendor=./opt/eclipse/kura_6.0.0-SNAPSHOT_linux
dpkg-deb --fsys-tarfile "$core" | tar -xf - -C verification \
  "$vendor/bin/gen_config_ini.sh" "$vendor/bin/start_kura_background.sh" \
  "$vendor/install/kura.service" "$vendor/libexec/firewall-publish/cohort.json" \
  "$vendor/plugins/3s/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar" \
  "$vendor/libexec/key-recovery/lib/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar"
extracted="verification/${vendor#./}"
cp "$extracted/bin/gen_config_ini.sh" verification/gen_config_ini.sh
cmp "$extracted/plugins/3s/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar" "$extracted/libexec/key-recovery/lib/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar"
cmp "$extracted/plugins/3s/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar" maven/org/eclipse/kura/org.eclipse.kura.api/3.0.0-SNAPSHOT/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar
grep -Fx 'Environment=KURA_NM_STARTUP_ARGS=/etc/kura-startup/nm-owner.jvm.args' "$extracted/install/kura.service"
grep -Fx '# YOFC-KURA-PACKAGED-NM-ARGS-V1' "$extracted/bin/start_kura_background.sh"
python3 -B - "$extracted" <<'PY'
import hashlib,json,re,sys,zipfile
from pathlib import Path
root=Path(sys.argv[1])
hashfile=lambda name:hashlib.sha256((root/name).read_bytes()).hexdigest()
paired=json.loads((root/'libexec/firewall-publish/cohort.json').read_text())
assert paired['mainUnitSha256']==hashfile('install/kura.service')
with zipfile.ZipFile(root/'plugins/3s/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar') as archive:
    raw=re.sub(r'\r?\n ', '', archive.read('META-INF/MANIFEST.MF').decode())
    for pkg in ('channel','comm','driver','message'):
        assert re.search(r'org\.eclipse\.kura\.'+pkg+r';version="2\.0\.0"',raw), pkg
print('Core, recovery and staged Maven API2 are byte-equivalent. Firewall cohort pins the vendor unit.')
PY
dpkg-deb --fsys-tarfile "$net" | tar -xOf - ./opt/eclipse/kura/siblings/networking/5s/org.eclipse.kura.nm-2.0.0-SNAPSHOT.jar | cmp - source/kura-networking/bundles/org.eclipse.kura.nm/target/org.eclipse.kura.nm-2.0.0-SNAPSHOT.jar
sha256sum verification/bridge.jar verification/gen_config_ini.sh "$extracted/install/kura.service" "$extracted/bin/start_kura_background.sh" "$extracted/plugins/3s/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar"
VERIFY

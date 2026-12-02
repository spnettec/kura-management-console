#!/bin/bash
set -euo pipefail
r="$PWD/.management-restart-20261201/candidate-r85"
before="$PWD/.management-restart-20261201/release-r37/artifacts/seven"
packager=sha256:18ffb323c2f32d8aa17cdc07bf06be60ca3c307e44f1ed794861d5247fe24618
for stage in plc4x build-all rust-build; do test "$(cat "$r/evidence/$stage.exit")" = 0; done
mkdir "$r/verification/seven"
core=$(find "$r/source/kura/kura/distrib/kura-core/target" -maxdepth 1 -name '*_arm64.deb')
test -f "$core"
cp "$core" "$r/verification/seven/kura-core.deb"
for repo in kura-networking kura-management-ui kura-deployment kura-wires kura-cloud; do
    files=("$r/source/$repo/distrib/target/deb/"*.deb)
    test "${#files[@]}" = 1
    cp "${files[0]}" "$r/verification/seven/$repo.deb"
done
docker --context orbstack run --rm -i --network none --memory 390m --cpus 1 --label com.yofc.acceptance.run=r85-build \
    --mount "type=bind,src=$r,dst=/work" --mount "type=bind,src=$before,dst=/prior,readonly" \
    --entrypoint /bin/bash "$packager" -se <<'PACK'
set -euo pipefail
d=/work/verification
c=/work/source
core="$d/seven/kura-core.deb"
vendor=./opt/eclipse/kura_6.0.0-SNAPSHOT_linux
extract() { dpkg-deb --fsys-tarfile "$1" | tar -xOf - "$2"; }
extract "$core" "$vendor/bin/gen_config_ini.sh" > "$d/gen_config_ini.sh"
extract "$core" "$vendor/libexec/key-backup/manifest.json" > "$d/core-manifest.json"
api=org.eclipse.kura.api-3.0.0-SNAPSHOT.jar
extract "$core" "$vendor/plugins/3s/$api" > "$d/api.jar"
extract "$core" "$vendor/libexec/key-recovery/lib/$api" > "$d/recovery-api.jar"
cmp "$d/api.jar" "$d/recovery-api.jar"
cmp "$d/api.jar" "/work/maven/org/eclipse/kura/org.eclipse.kura.api/3.0.0-SNAPSHOT/$api"
for spec in     'kura-deployment:org.eclipse.kura.core.deployment:4s:2.0.0-SNAPSHOT:deployment' \
    'kura-deployment:org.eclipse.kura.hook.file.move.provider:5s:2.0.0-SNAPSHOT:deployment' \
    'kura-cloud:org.eclipse.kura.cloudconnection.kapua.mqtt.provider:4s:3.0.0-SNAPSHOT:cloud'
do
    IFS=: read -r repo bundle level version addon <<< "$spec"
    jar=$bundle-$version.jar
    extract "$d/seven/$repo.deb" "./opt/eclipse/kura/siblings/$addon/$level/$jar" | cmp - "$c/$repo/bundles/$bundle/target/$jar"
    printf '%s %s matches reactor\n' "$repo" "$jar"
done
web=org.eclipse.kura.web2
extract "$d/seven/kura-management-ui.deb" "./opt/eclipse/kura/siblings/management-ui/6s/${web}_3.0.0-SNAPSHOT.jar" \
  | cmp - "$c/kura-management-ui/bundles/$web/target/$web-3.0.0-SNAPSHOT.jar"
printf 'GWT web2 matches reactor\n'
bridge=org.eclipse.kura.management.bridge
cp "$c/kura-networking/bundles/$bridge/target/$bridge-1.0.0-SNAPSHOT.jar" "$d/bridge.jar"
elf=/work/agent-target/release/yofc-management-agent
hash() { sha256sum "$1" | cut -d' ' -f1; }
rev=$(awk '$1=="kura-management-agent"{print substr($3,1,7)}' /work/evidence/lineage.tsv)
python3 -B /work/agent-canonical/packaging/build.py deb --binary "$elf" --sha256 "$(hash "$elf")" \
    --architecture arm64 --version "0.1.0~r85.1.$rev-1" --destination /work/agent-output \
    --source-manifest /work/agent-canonical/source-manifest.json --bridge-bundle "$d/bridge.jar" \
    --bridge-sha256 "$(hash "$d/bridge.jar")" --core-loader-sha256 "$(hash "$d/gen_config_ini.sh")" \
    --runtime-profile native-nonroot-v1 > /work/evidence/agent-build.json
cp /work/agent-output/*.deb "$d/seven/kura-management-agent.deb"
extract "$d/seven/kura-management-agent.deb" "./usr/share/kura-management-agent/java/$bridge.jar" | cmp - "$d/bridge.jar"
extract "$d/seven/kura-management-agent.deb" "./usr/bin/yofc-management-agent" | cmp - "$elf"
for deb in "$d/seven/"*.deb; do
    old="/prior/${deb##*/}"
    dpkg --compare-versions "$(dpkg-deb -f "$deb" Version)" gt "$(dpkg-deb -f "$old" Version)"
    dpkg-deb -f "$deb" Package Version Architecture
done
sha256sum "$d/seven/"*.deb "$d/"{api.jar,recovery-api.jar,bridge.jar,gen_config_ini.sh,core-manifest.json} "$elf"
PACK

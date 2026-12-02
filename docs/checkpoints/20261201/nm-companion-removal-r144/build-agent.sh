#!/bin/bash
set -euo pipefail
umask 077
b="$PWD/.management-restart-20261201/nm-companion-removal-r144b"
prior="$PWD/.management-restart-20261201/nm-companion-removal-r144/agent-deb"
protocol="$PWD/.management-restart-20261201/protocol-release-r9/artifacts/f4ad90a01c89851e3fe858b403fc252361fab1d8"
packager=sha256:18ffb323c2f32d8aa17cdc07bf06be60ca3c307e44f1ed794861d5247fe24618
rust=sha256:7cf1e580ef5539f03b58560753e8ab84c8c360960d99dff714004aa98f203977
rev=$(cat "$b/evidence/agent-revision")
run_stage() {
    local name="$1"
    shift
    local rc=0
    "$@" >"$b/evidence/$name.log" 2>&1 || rc=$?
    printf '%s\n' "$rc" >"$b/evidence/$name.exit"
    tail -12 "$b/evidence/$name.log"
    test "$rc" = 0
}
run_stage agent-source docker --context orbstack run --rm --network none --memory 350m --cpus 1 --label com.yofc.acceptance.run=r144b-build --mount "type=bind,src=$b,dst=/work" --mount "type=bind,src=$protocol,dst=/input,readonly" --entrypoint /bin/bash "$packager" -ec 'python3 -B /work/agent-checkout/packaging/build.py source --protocol /input/yofc-management-protocol-0.1.0.crate --protocol-release /input/protocol-release.json --destination /work/agent-source >/dev/null; sha256sum /work/agent-source/source-manifest.json'
cache="$PWD/.management-restart-20261201/nm-native-retirement-r130/agent-target/release"
mkdir -p "$b/agent-target/release"
base=(docker --context orbstack run --rm --network none --memory 2200m --cpus 2 --label com.yofc.acceptance.run=r144b-build
      --mount "type=bind,src=$b,dst=/work" --mount "type=bind,src=$HOME/.cargo/registry,dst=/cargo/registry,readonly"
      -w /work/agent-source -e CARGO_HOME=/cargo -e CARGO_TARGET_DIR=/work/agent-target --entrypoint /bin/bash "$rust")
# Docker options must precede the image.
rust_image="${base[${#base[@]}-1]}"
unset 'base[${#base[@]}-1]'
for part in build deps .fingerprint; do
    test -d "$cache/$part"
    base+=(--mount "type=bind,src=$cache/$part,dst=/work/agent-target/release/$part")
done
base+=("$rust_image")
run_stage rust-build "${base[@]}" -ec 'export PATH=/usr/local/rustup/toolchains/1.95.0-aarch64-unknown-linux-gnu/bin:$PATH; rustc -vV; cargo -V; cargo build --locked --offline --release --jobs 2'
for attempt in $(seq 1 300); do
    if test -f "$b/evidence/pair-inputs.exit"; then break; fi
    sleep 2
done
test "$(cat "$b/evidence/pair-inputs.exit")" = 0
rc=0
docker --context orbstack run --rm -i --network none --memory 390m --cpus 1 --label com.yofc.acceptance.run=r144b-build --mount "type=bind,src=$b,dst=/work" --mount "type=bind,src=$prior,dst=/prior,readonly" --entrypoint /bin/bash "$packager" -se -- "0.1.0~r144.2.${rev:0:7}-1" >"$b/evidence/agent-package.log" 2>&1 <<'PACK' || rc=$?
set -euo pipefail
cd /work
hash() { sha256sum "$1" | cut -d' ' -f1; }
elf=agent-target/release/yofc-management-agent
python3 -B agent-source/packaging/build.py deb --binary "$elf" --sha256 "$(hash "$elf")" --architecture arm64 --version "$1" --destination /work/agent-deb --source-manifest /work/agent-source/source-manifest.json --bridge-bundle /work/verification/bridge.jar --bridge-sha256 "$(hash verification/bridge.jar)" --core-loader-sha256 "$(hash verification/gen_config_ini.sh)" --runtime-profile native-nonroot-v1 >evidence/agent-build.json
deb=$(find agent-deb -maxdepth 1 -name '*.deb')
old=$(find /prior -maxdepth 1 -name '*.deb')
dpkg --compare-versions "$(dpkg-deb -f "$deb" Version)" gt "$(dpkg-deb -f "$old" Version)"
dpkg-deb --fsys-tarfile "$deb" | tar -xOf - ./usr/bin/yofc-management-agent | cmp - "$elf"
dpkg-deb --fsys-tarfile "$deb" | tar -xOf - ./usr/lib/kura-management-agent/runtime_setup.py | cmp - agent-checkout/packaging/runtime_setup.py
dpkg-deb --fsys-tarfile "$deb" | tar -xOf - ./usr/share/kura-management-agent/java/org.eclipse.kura.management.bridge.jar | cmp - verification/bridge.jar
dpkg-deb --fsys-tarfile "$deb" | tar -xOf - ./usr/share/kura-management-agent/kura-nm-startup.conf | cmp - agent-checkout/packaging/kura-nm-startup.conf
dpkg-deb -f "$deb" Package Version Architecture
sha256sum "$deb" "$elf"
python3 -B agent-source/packaging/build.py nm-observer-deb --version "$1" --destination /work/observer-deb --source-manifest /work/agent-source/source-manifest.json >evidence/observer-build.json
observer=$(find observer-deb -maxdepth 1 -name "*.deb")
dpkg-deb -f "$observer" Package Version Architecture Depends
unit=./usr/lib/systemd/system/kura-management-nm-firewall-boot.service
dpkg-deb --fsys-tarfile "$observer" | tar -xOf - "$unit" | cmp - agent-checkout/packaging/kura-management-nm-firewall-boot.service
dpkg-deb --ctrl-tarfile "$observer" | tar -xOf - ./prerm | grep -F 'exec /usr/bin/python3 -I -B /usr/lib/kura-management-nm-observer/maintenance.py'
dpkg-deb --fsys-tarfile "$observer" | tar -xOf - ./usr/lib/kura-management-nm-observer/maintenance.py | cmp - agent-checkout/packaging/nm_companion_maintenance.py
sha256sum "$observer"
PACK
printf '%s\n' "$rc" >"$b/evidence/agent-package.exit"
tail -15 "$b/evidence/agent-package.log"
exit "$rc"

#!/bin/bash
set -euo pipefail
umask 077
b="$PWD/.management-restart-20261201/nm-maintenance-r93"
prior="$PWD/.management-restart-20261201/maintenance-review-r91/generation-pair/agent-deb"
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
run_stage agent-source docker --context orbstack run --rm --network none --memory 350m --cpus 1 --label com.yofc.acceptance.run=r93-build --mount "type=bind,src=$b,dst=/work" --mount "type=bind,src=$protocol,dst=/input,readonly" --entrypoint /bin/bash "$packager" -ec 'python3 -B /work/agent-checkout/packaging/build.py source --protocol /input/yofc-management-protocol-0.1.0.crate --protocol-release /input/protocol-release.json --destination /work/agent-source >/dev/null; sha256sum /work/agent-source/source-manifest.json'
base=(docker --context orbstack run --rm --network none --memory 2200m --cpus 2 --label com.yofc.acceptance.run=r93-build
      --mount "type=bind,src=$b,dst=/work" --mount "type=bind,src=$HOME/.cargo/registry,dst=/cargo/registry,readonly"
      -w /work/agent-source -e CARGO_HOME=/cargo -e CARGO_TARGET_DIR=/work/agent-target --entrypoint /bin/bash "$rust")
run_stage rust-build "${base[@]}" -ec 'export PATH=/usr/local/rustup/toolchains/1.95.0-aarch64-unknown-linux-gnu/bin:$PATH; rustc -vV; cargo -V; cargo build --locked --offline --release --jobs 2'
run_stage rust-nm-test "${base[@]}" -ec 'export PATH=/usr/local/rustup/toolchains/1.95.0-aarch64-unknown-linux-gnu/bin:$PATH; export KURA_NM_MAINTENANCE_TEST_OUTPUT=/work/private/nm-canonical; cargo test --locked --offline --release --jobs 2 maintenance_uses_the_original_nm_journal_and_terminal_receipt'
rc=0
docker --context orbstack run --rm -i --network none --memory 390m --cpus 1 --label com.yofc.acceptance.run=r93-build --mount "type=bind,src=$b,dst=/work" --mount "type=bind,src=$prior,dst=/prior,readonly" --entrypoint /bin/bash "$packager" -se -- "0.1.0~r93.1.${rev:0:7}-1" >"$b/evidence/agent-package.log" 2>&1 <<'PACK' || rc=$?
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
cp "$deb" verification/deploy/kura-management-agent.deb
(cd verification/deploy && sha256sum *.deb) >evidence/seven-candidate.sha256
dpkg-deb -f "$deb" Package Version Architecture
sha256sum "$deb" "$elf"
PACK
printf '%s\n' "$rc" >"$b/evidence/agent-package.exit"
tail -15 "$b/evidence/agent-package.log"
exit "$rc"

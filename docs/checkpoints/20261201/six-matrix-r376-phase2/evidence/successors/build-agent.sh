#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); sources=$(dirname "$r"); workspace=$(dirname "$sources"); e="$r/evidence"
rev_full=$(git -C "$workspace/kura-management-agent" rev-parse 017f79922f)   # resolved from the short id; an earlier hand-typed copy ended in 4d instead of 4f
git -C "$workspace/kura-management-agent" worktree prune
if ! test -d "$r/agent-source"; then
    git -C "$workspace/kura-management-agent" worktree add --detach "$r/agent-source" "$rev_full" > "$e/agent-worktree.log" 2>&1
else
    echo "agent-source worktree already present" >> "$e/agent-worktree.log"
fi
test "$(git -C "$r/agent-source" rev-parse HEAD)" = "$rev_full"
repo="$r/agent-source"
cache="$sources/wires-successor/cache"; image=sha256:7cf1e580ef5539f03b58560753e8ab84c8c360960d99dff714004aa98f203977
protocol="$sources/protocol-release-r9/artifacts/f4ad90a01c89851e3fe858b403fc252361fab1d8"
bridge="$sources/nm-broker-vlan-r220/artifacts/bridge-input.jar"
test -z "$(git -C "$repo" status --short)"; git -C "$repo" rev-parse HEAD > "$e/agent-revision"
rev=$(cut -c1-7 "$e/agent-revision"); version="0.1.0~r377.$rev-1"; printf '%s\n' "$version" > "$e/agent-version"
run() { "$r/control/record.sh" "$@"; }
if ! test -d "$r/artifacts/release-source-2"; then
    run agent-source python3.12 "$repo/packaging/build.py" source --protocol "$protocol/yofc-management-protocol-0.1.0.crate" --protocol-release "$protocol/protocol-release.json" --destination "$r/artifacts/release-source-2"
else
    echo "staged source already present from the first attempt (same commit $(git -C "$repo" rev-parse HEAD))" > "$e/agent-source.log"
fi
run arm64-build docker --context orbstack run --rm --name yofc-r377-agent-arm64-build --label org.yofc.kura.fixture=r377-agent-build --platform linux/arm64 --network none --cpus 3 --memory 3000m \
    --mount "type=bind,src=$r/artifacts/release-source-2,dst=/source,readonly" \
    --mount "type=bind,src=$cache/cargo-home,dst=/usr/local/cargo" \
    --mount "type=bind,src=$cache/agent-target,dst=/target" \
    --mount "type=bind,src=$r/artifacts,dst=/artifacts" \
    --mount "type=bind,src=$bridge,dst=/bridge.jar,readonly" \
    -e CARGO_TARGET_DIR=/target -e "AGENT_R377_DEB_VERSION=$version" -w /source "$image" bash -ec '
  rust_bin=/usr/local/rustup/toolchains/1.95.0-aarch64-unknown-linux-gnu/bin
  export PATH="$rust_bin:$PATH" RUSTC="$rust_bin/rustc" PYTHONDONTWRITEBYTECODE=1
  test "$(uname -m)" = aarch64; cargo --version; sha256sum source-manifest.json /bridge.jar
  cargo test --release --offline --locked -j 3 --bin yofc-management-agent -- linux_lock
  cargo build --release --offline --locked -j 3 --bin yofc-management-agent
  install -m 0755 /target/release/yofc-management-agent /artifacts/yofc-management-agent-arm64
  binary_digest=$(sha256sum /artifacts/yofc-management-agent-arm64 | cut -d" " -f 1)
  test -e /artifacts/agent-deb/package.json || python3 packaging/build.py deb --binary /artifacts/yofc-management-agent-arm64 --sha256 "$binary_digest" --architecture arm64 --version "$AGENT_R377_DEB_VERSION" --destination /artifacts/agent-deb --source-manifest source-manifest.json --bridge-bundle /bridge.jar --bridge-sha256 55d18528083ba60bb3e5aaa6030e53c923133e49db1a305004ad2ecc6eb03f6b --core-loader-sha256 547a54ef690cb38f4895bfd659883c32a0003addb53bd633a236daffc706b033 --runtime-profile native-nonroot-v1
  python3 packaging/build.py nm-observer-deb --version "$AGENT_R377_DEB_VERSION" --destination /artifacts/observer-deb --source-manifest source-manifest.json
  dpkg-deb -f /artifacts/agent-deb/*.deb Package Version Architecture; dpkg-deb -f /artifacts/observer-deb/*.deb Package Version Architecture Depends
  sha256sum /artifacts/agent-deb/*.deb /artifacts/observer-deb/*.deb'

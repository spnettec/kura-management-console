#!/bin/bash
set -euo pipefail
round=$(cd "$(dirname "$0")/.." && pwd)
cache="$round/../wires-successor/cache"
image=sha256:7cf1e580ef5539f03b58560753e8ab84c8c360960d99dff714004aa98f203977
bridge="$round/../nm-broker-vlan-r220/artifacts/bridge-input.jar"
d=(docker --context orbstack)
[[ $("${d[@]}" image inspect --format '{{.Architecture}}' "$image") == arm64 ]]
revision=$(cut -c1-7 "$round/evidence/agent-lineage")
version="0.1.0~r230.$revision-1"
printf '%s\n' "$version" > "$round/evidence/agent-version"
"${d[@]}" run --rm --name yofc-r230-agent-arm64-build --label org.yofc.kura.fixture=r230-agent-build --platform linux/arm64 --network none --cpus 2 --memory 3000m \
    --mount "type=bind,src=$round/agent-release-source,dst=/source,readonly" \
    --mount "type=bind,src=$cache/cargo-home,dst=/usr/local/cargo" \
    --mount "type=bind,src=$cache/agent-target,dst=/target" \
    --mount "type=bind,src=$round/artifacts,dst=/artifacts" \
    --mount "type=bind,src=$bridge,dst=/bridge.jar,readonly" \
    -e CARGO_TARGET_DIR=/target -e "AGENT_R230_DEB_VERSION=$version" -w /source "$image" bash -ec '
  rust_bin=/usr/local/rustup/toolchains/1.95.0-aarch64-unknown-linux-gnu/bin
  export PATH="$rust_bin:$PATH" RUSTC="$rust_bin/rustc" PYTHONDONTWRITEBYTECODE=1
  test "$(uname -m)" = aarch64
  cargo --version
  rustc --version
  sha256sum source-manifest.json /bridge.jar
  cargo test --release --offline --locked -j 2 --bin yofc-management-agent -- confirmed_initial_nat_observation
  cargo build --release --offline --locked -j 2 --bin yofc-management-agent
  install -m 0755 /target/release/yofc-management-agent /artifacts/yofc-management-agent-arm64
  file /artifacts/yofc-management-agent-arm64
  binary_digest=$(sha256sum /artifacts/yofc-management-agent-arm64 | cut -d " " -f 1)
  python3 packaging/build.py deb --binary /artifacts/yofc-management-agent-arm64 --sha256 "$binary_digest" --architecture arm64 --version "$AGENT_R230_DEB_VERSION" --destination /artifacts/agent-deb --source-manifest source-manifest.json --bridge-bundle /bridge.jar --bridge-sha256 55d18528083ba60bb3e5aaa6030e53c923133e49db1a305004ad2ecc6eb03f6b --core-loader-sha256 547a54ef690cb38f4895bfd659883c32a0003addb53bd633a236daffc706b033 --runtime-profile native-nonroot-v1
  python3 packaging/build.py nm-observer-deb --version "$AGENT_R230_DEB_VERSION" --destination /artifacts/observer-deb --source-manifest source-manifest.json
  dpkg-deb -f /artifacts/agent-deb/*.deb Package Version Architecture
  dpkg-deb -f /artifacts/observer-deb/*.deb Package Version Architecture Depends
  sha256sum /artifacts/{agent-deb,observer-deb}/*.deb
'

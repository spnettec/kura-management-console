#!/bin/bash
# Linux check of the agent working tree. Args after "--" go to the test binary (libtest filters, --exact, --nocapture).
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd); sources=$(dirname "$r"); repo="$sources/../kura-management-agent"
cache="$sources/wires-successor/cache"; image=sha256:7cf1e580ef5539f03b58560753e8ab84c8c360960d99dff714004aa98f203977
exec docker --context orbstack run --rm --platform linux/arm64 --network none --cpus 3 --memory 3000m \
    --mount "type=bind,src=$sources/..,dst=$sources/..,readonly" \
    --mount "type=bind,src=$cache/cargo-home,dst=/usr/local/cargo" \
    --mount "type=bind,src=$cache/agent-target,dst=/target" \
    -e CARGO_TARGET_DIR=/target -w "$repo" "$image" bash -ec '
  rust_bin=/usr/local/rustup/toolchains/1.95.0-aarch64-unknown-linux-gnu/bin
  export PATH="$rust_bin:$PATH" RUSTC="$rust_bin/rustc"
  cargo test --release --offline --locked -j 3 --bin yofc-management-agent -- "$@"' bash "$@"

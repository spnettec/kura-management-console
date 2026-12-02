#!/bin/bash
set -euo pipefail
r="$PWD/.management-restart-20261201/candidate-r85"
image=sha256:7cf1e580ef5539f03b58560753e8ab84c8c360960d99dff714004aa98f203977
docker --context orbstack run --rm --network none --memory 1900m --cpus 2 --label com.yofc.acceptance.run=r85-agent-build \
  --mount "type=bind,src=$r,dst=/work" --mount "type=bind,src=$HOME/.cargo/registry,dst=/cargo/registry,readonly" \
  -w /work/agent-canonical -e CARGO_HOME=/cargo -e CARGO_TARGET_DIR=/work/agent-target \
  --entrypoint /bin/bash "$image" -ec 'export PATH=/usr/local/rustup/toolchains/1.95.0-aarch64-unknown-linux-gnu/bin:$PATH; rustc -vV; cargo -V; cargo build --locked --offline --release --jobs 2'

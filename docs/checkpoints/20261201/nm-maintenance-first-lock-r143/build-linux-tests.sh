#!/bin/bash
set -euo pipefail
umask 077
root="$PWD/.management-restart-20261201/nm-maintenance-first-lock-r143"
rust=sha256:7cf1e580ef5539f03b58560753e8ab84c8c360960d99dff714004aa98f203977
test "$(cat "$root/evidence/rust-build.exit")" = 0
docker --context orbstack run --rm --network none --memory 2200m --cpus 2 \
  --label com.yofc.acceptance.run=r143-test \
  --mount "type=bind,src=$PWD/.management-restart-20261201/nm-native-retirement-r130/agent-target/release/deps,dst=/work/agent-target/release/deps" \
  --mount "type=bind,src=$PWD/.management-restart-20261201/nm-native-retirement-r130/agent-target/release/build,dst=/work/agent-target/release/build" \
  --mount "type=bind,src=$PWD/.management-restart-20261201/nm-native-retirement-r130/agent-target/release/.fingerprint,dst=/work/agent-target/release/.fingerprint" \
  --mount "type=bind,src=$root,dst=/work" \
  --mount "type=bind,src=$HOME/.cargo/registry,dst=/cargo/registry,readonly" \
  -w /work/agent-source -e CARGO_HOME=/cargo -e CARGO_TARGET_DIR=/work/agent-target \
  --entrypoint /bin/bash "$rust" -ec '
    export PATH=/usr/local/rustup/toolchains/1.95.0-aarch64-unknown-linux-gnu/bin:$PATH
    cargo test --locked --offline --release --jobs 2 --no-run --bin yofc-management-agent --message-format=json
  ' > "$root/evidence/linux-test-build.jsonl" 2> "$root/evidence/linux-test-build.log"
printf '0\n' > "$root/evidence/linux-test-build.exit"
binary=$(python3 - "$root/evidence/linux-test-build.jsonl" <<'PY'
import json, sys
with open(sys.argv[1]) as stream:
    products=[m["executable"] for line in stream if (m:=json.loads(line)).get("reason")=="compiler-artifact" and m.get("target",{}).get("name")=="yofc-management-agent" and m["profile"]["test"] and m["executable"]]
assert len(products)==1 and products[0].startswith("/work/agent-target/")
print(products[0].removeprefix("/work/"))
PY
)
cached="$PWD/.management-restart-20261201/nm-native-retirement-r130/$binary"
install -m700 "$cached" "$root/verification/nm-linux-test"
(cd "$root/verification" && shasum -a 256 nm-linux-test > nm-linux-test.sha256)

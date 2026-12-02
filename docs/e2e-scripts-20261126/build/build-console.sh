#!/bin/bash
# Build only the registered commit and emit the immutable local ARM64 image ID.
set -euo pipefail
repo=${1:?console Git repository}
revision=${2:?full console Git commit}
out=${3:?new output directory}
[[ "$revision" =~ ^[0-9a-f]{40}$ ]]
test "$(git -C "$repo" rev-parse --verify "$revision^{commit}")" = "$revision"
mkdir -m 700 "$out"
git -C "$repo" archive --format=tar "$revision" -- Cargo.toml Cargo.lock rust-toolchain.toml \
    crates migrations frontend/react docs/openapi-v1.json docker | docker --context orbstack build --platform linux/arm64 \
    --file docker/Dockerfile --label "org.opencontainers.image.revision=$revision" --iidfile "$out/image.id" - >&2
image=$(cat "$out/image.id")
[[ "$image" =~ ^sha256:[0-9a-f]{64}$ ]]
test "$(docker --context orbstack image inspect --format '{{.Id}} {{.Os}}/{{.Architecture}} {{index .Config.Labels "org.opencontainers.image.revision"}}' "$image")" = "$image linux/arm64 $revision"
printf '%s\n' "$image"

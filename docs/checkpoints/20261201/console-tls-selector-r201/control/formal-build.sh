#!/bin/bash
set -euo pipefail
umask 077
workspace=/Users/heyoulin/iot-kura-develop/git
repo="$workspace/kura-management-console"
root="$workspace/.management-restart-20261201/console-tls-selector-r201"
revision=fd1f9063b59f96f3baedf08ea8475eaa8f3db881
test "$(git -C "$repo" rev-parse "$revision")" = "$revision"
test ! -e "$root/evidence/rebuild-image-id.txt"
git -C "$repo" archive --format=tar "$revision" Cargo.toml Cargo.lock rust-toolchain.toml crates migrations docs/openapi-v1.json     docker/Dockerfile docker/Dockerfile.dockerignore docker/entrypoint.sh frontend/react/package.json frontend/react/package-lock.json     frontend/react/index.html frontend/react/tsconfig.json frontend/react/vite.config.ts frontend/react/src     | docker --context orbstack build --platform linux/arm64 --progress plain -f docker/Dockerfile         --label "org.opencontainers.image.revision=$revision"         --iidfile "$root/evidence/rebuild-image-id.txt" -t yofc-console-arm64:r201-selector-rebuild -
